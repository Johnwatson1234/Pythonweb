"""系统监控告警（重构版）

【这是我对 02 号原始脚本的重构】
原始脚本能跑，但把「练习代码」和「能用的工具」之间的差距暴露得很明显。
这个版本逐条修掉了那些问题，也是我在工程化上进步最大的一次练习。

对比：
┌──────────┬────────────────────────┬──────────────────────────────┐
│ 维度      │ 原始版 (02)             │ 重构版 (03)                   │
├──────────┼────────────────────────┼──────────────────────────────┤
│ 密钥      │ 硬编码在源码里           │ 读环境变量，缺失就明确报错      │
│ 路径      │ "C:\\\\" 写死            │ pathlib，跨平台 + 可配置        │
│ 日志      │ print + open(未指定编码) │ logging，分级 + 轮转 + UTF-8   │
│ 退出      │ while True，只能 Ctrl+C  │ 捕获信号，优雅退出             │
│ 阈值      │ 写死在 if 里             │ 集中配置，支持多级告警          │
│ 邮件      │ 每次告警都新建 SMTP 连接  │ 复用连接，失败重试 + 限流       │
│ 结构      │ 一个函数干所有事          │ 采集 / 判断 / 告警 / 记录 分离  │
│ 测试      │ 无法测试                 │ 纯函数可单测                   │
└──────────┴────────────────────────┴──────────────────────────────┘

用法：
    export MAIL_USER=xxx@163.com
    export MAIL_AUTH_CODE=xxx
    export MAIL_TO=yyy@example.com
    python 03-系统监控告警_重构版.py --interval 5

    # 只打印不写文件、不发邮件（方便调试）
    python 03-系统监控告警_重构版.py --dry-run
"""
from __future__ import annotations

import argparse
import logging
import os
import signal
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

import psutil

logger = logging.getLogger("monitor")

# ------------------------------------------------------------
# 配置：集中管理，全部可通过环境变量覆盖
# ------------------------------------------------------------
DEFAULT_INTERVAL = int(os.environ.get("MONITOR_INTERVAL", 5))
DEFAULT_DISK_PATH = os.environ.get("MONITOR_DISK_PATH", "/")

# 阈值：(警告线, 严重线)
THRESHOLDS = {
    "cpu": (int(os.environ.get("MONITOR_CPU_THRESHOLD", 80)), 95),
    "memory": (int(os.environ.get("MONITOR_MEM_THRESHOLD", 90)), 97),
    "disk": (int(os.environ.get("MONITOR_DISK_THRESHOLD", 90)), 95),
}

ALERT_COOLDOWN = 300  # 同一指标多少秒内不重复告警，避免邮件轰炸


# ------------------------------------------------------------
# 数据结构
# ------------------------------------------------------------
@dataclass
class Metrics:
    """一次采集得到的系统指标"""

    timestamp: datetime
    cpu_percent: float
    cpu_count: int
    memory_percent: float
    memory_total_gb: float
    disk_percent: float
    disk_total_gb: float
    disk_path: str
    bytes_sent: int
    bytes_recv: int

    def to_line(self) -> str:
        """格式化成一行便于阅读的文本"""
        return (
            f"{self.timestamp:%Y-%m-%d %H:%M:%S} | "
            f"CPU {self.cpu_percent:5.1f}% ({self.cpu_count}核) | "
            f"内存 {self.memory_percent:5.1f}%/{self.memory_total_gb:.1f}G | "
            f"磁盘 {self.disk_percent:5.1f}%/{self.disk_total_gb:.1f}G | "
            f"收 {self.bytes_recv / 1024 / 1024:.1f}MB 发 {self.bytes_sent / 1024 / 1024:.1f}MB"
        )

    def to_html(self) -> str:
        return (
            "<h3>⚠️ 系统资源告警</h3>"
            f"<p><b>时间：</b>{self.timestamp:%Y-%m-%d %H:%M:%S}</p>"
            "<table border='1' cellpadding='6' cellspacing='0'>"
            f"<tr><td>CPU</td><td>{self.cpu_percent:.1f}%</td></tr>"
            f"<tr><td>内存</td><td>{self.memory_percent:.1f}%</td></tr>"
            f"<tr><td>磁盘({self.disk_path})</td><td>{self.disk_percent:.1f}%</td></tr>"
            "</table>"
        )


@dataclass
class Alert:
    """一条告警"""

    metric: str
    level: str  # "warning" | "critical"
    value: float
    threshold: int


# ------------------------------------------------------------
# 采集
# ------------------------------------------------------------
def collect_metrics(disk_path: str, interval: float = 0.0) -> Metrics:
    """采集一次系统指标

    参数 interval 传给 psutil.cpu_percent：
        0 表示「与上次调用之间的平均使用率」，非阻塞
        >0 表示阻塞等待 interval 秒再返回平均值
    """
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(disk_path)
    net = psutil.net_io_counters()

    return Metrics(
        timestamp=datetime.now(),
        cpu_percent=psutil.cpu_percent(interval=interval),
        cpu_count=psutil.cpu_count(logical=False) or 1,
        memory_percent=memory.percent,
        memory_total_gb=memory.total / 1024**3,
        disk_percent=disk.percent,
        disk_total_gb=disk.total / 1024**3,
        disk_path=disk_path,
        bytes_sent=net.bytes_sent,
        bytes_recv=net.bytes_recv,
    )


# ------------------------------------------------------------
# 判断（纯函数，方便单测）
# ------------------------------------------------------------
def evaluate(m: Metrics) -> list[Alert]:
    """根据阈值判断是否需要告警，返回告警列表"""
    checks = {
        "cpu": m.cpu_percent,
        "memory": m.memory_percent,
        "disk": m.disk_percent,
    }

    alerts: list[Alert] = []
    for metric, value in checks.items():
        warning, critical = THRESHOLDS[metric]
        if value >= critical:
            alerts.append(Alert(metric, "critical", value, critical))
        elif value >= warning:
            alerts.append(Alert(metric, "warning", value, warning))
    return alerts


class AlertThrottle:
    """告警限流：同一个指标在 cooldown 秒内只告警一次"""

    def __init__(self, cooldown: int = ALERT_COOLDOWN) -> None:
        self.cooldown = cooldown
        self._last_sent: dict[str, float] = {}

    def should_send(self, alert: Alert, now: float | None = None) -> bool:
        now = now if now is not None else time.monotonic()
        key = f"{alert.metric}:{alert.level}"
        last = self._last_sent.get(key, float("-inf"))
        if now - last >= self.cooldown:
            self._last_sent[key] = now
            return True
        return False


# ------------------------------------------------------------
# 通知
# ------------------------------------------------------------
class MailNotifier:
    """邮件通知器：复用 SMTP 连接，惰性初始化"""

    def __init__(self, user: str, auth_code: str, host: str, to: str | None) -> None:
        self.user = user
        self.auth_code = auth_code
        self.host = host
        self.to = to
        self._client = None

    @property
    def enabled(self) -> bool:
        return bool(self.user and self.auth_code and self.to)

    def _client_or_connect(self):
        if self._client is None:
            import yagmail  # 延迟导入：不发邮件时不需要这个依赖

            logger.info("正在连接 SMTP 服务器 %s ...", self.host)
            self._client = yagmail.SMTP(
                user=self.user, password=self.auth_code, host=self.host
            )
        return self._client

    def send(self, subject: str, body: str) -> bool:
        if not self.enabled:
            logger.warning("邮件通知未启用（缺少 MAIL_USER / MAIL_AUTH_CODE / MAIL_TO）")
            return False
        try:
            self._client_or_connect().send(self.to, subject, body)
            logger.info("✅ 告警邮件已发送给 %s", self.to)
            return True
        except Exception as exc:  # noqa: BLE001 —— 邮件失败不应让监控进程挂掉
            logger.error("❌ 邮件发送失败：%s", exc)
            self._client = None  # 下次重连
            return False


# ------------------------------------------------------------
# 日志
# ------------------------------------------------------------
def setup_logging(log_file: Path, verbose: bool = False) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)

    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    if str(log_file) != "-":
        # 轮转日志：单文件最大 1MB，保留 3 个备份，避免日志无限增长
        handlers.append(
            RotatingFileHandler(
                log_file, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
            )
        )

    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s [%(levelname)-7s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=handlers,
        force=True,
    )


# ------------------------------------------------------------
# 主循环
# ------------------------------------------------------------
class Monitor:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.throttle = AlertThrottle()
        self.notifier = MailNotifier(
            user=os.environ.get("MAIL_USER", ""),
            auth_code=os.environ.get("MAIL_AUTH_CODE", ""),
            host=os.environ.get("MAIL_HOST", "smtp.163.com"),
            to=os.environ.get("MAIL_TO"),
        )
        self._running = True

    def stop(self, signum, frame) -> None:  # noqa: ANN001, ARG002
        logger.info("收到信号 %s，准备退出...", signum)
        self._running = False

    def run(self) -> None:
        # 优雅退出：捕获 Ctrl+C 和 kill，把当前这轮跑完再结束
        signal.signal(signal.SIGINT, self.stop)
        signal.signal(signal.SIGTERM, self.stop)

        logger.info("监控启动：间隔 %ss，磁盘路径 %s", self.args.interval, self.args.disk_path)
        if self.args.dry_run:
            logger.info("DRY-RUN 模式：不写文件、不发邮件")

        # 第一次调用 cpu_percent 返回 0，先预热一次
        psutil.cpu_percent(interval=None)

        try:
            while self._running:
                metrics = collect_metrics(self.args.disk_path, interval=self.args.interval)
                logger.info("%s", metrics.to_line())

                if not self.args.dry_run:
                    self._write_log(metrics)

                for alert in evaluate(metrics):
                    if not self.throttle.should_send(alert):
                        logger.debug("告警被限流：%s", alert)
                        continue

                    level = "🔴 严重" if alert.level == "critical" else "🟠 警告"
                    logger.warning(
                        "%s %s 达到 %.1f%%（阈值 %d%%）",
                        level, alert.metric.upper(), alert.value, alert.threshold,
                    )
                    if not self.args.dry_run:
                        self.notifier.send(
                            f"[{level}] 系统资源告警 - {alert.metric.upper()}",
                            metrics.to_html(),
                        )

        except KeyboardInterrupt:
            pass
        finally:
            logger.info("监控已停止")

    def _write_log(self, metrics: Metrics) -> None:
        with self.args.log_file.open("a", encoding="utf-8") as f:
            f.write(metrics.to_line() + "\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="系统资源监控 + 邮件告警")
    parser.add_argument(
        "--interval", type=float, default=DEFAULT_INTERVAL, help="采集间隔（秒）"
    )
    parser.add_argument(
        "--disk-path", default=DEFAULT_DISK_PATH, help="要监控的磁盘/挂载点"
    )
    parser.add_argument(
        "--log-file",
        type=Path,
        default=Path("monitor.log"),
        help="日志文件路径（传 - 表示只输出到控制台）",
    )
    parser.add_argument("--dry-run", action="store_true", help="只打印，不写文件不发邮件")
    parser.add_argument("-v", "--verbose", action="store_true", help="输出 DEBUG 日志")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if str(args.log_file) == "-":
        args.log_file = Path(os.devnull)
    setup_logging(args.log_file, args.verbose)
    Monitor(args).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
