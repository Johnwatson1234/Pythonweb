"""TCP 文件下载器

【复习阶段补全】
把「长度头 + 正文」的协议用在真实的文件传输上，并处理了几个容易忽略的问题：

    1. 文件可能很大 → 不能一次 recv 完，要分块读 + 写盘
    2. 文件不存在 → 服务端要返回明确错误，而不是直接断开
    3. 用户看不到进度 → 打印进度条
    4. 半途断开 → 校验实际收到的字节数与声明是否一致
    5. 安全 → 服务端必须防止 ../ 路径穿越

用法：
    # 服务端（把当前目录作为共享根目录）
    python 13-TCP文件下载器.py serve --port 9000

    # 客户端
    python 13-TCP文件下载器.py get --port 9000 --file README.md --out README.md
"""
from __future__ import annotations

import argparse
import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from utils import (  # noqa: E402
    ProtocolError,
    human_size,
    recv_exact,
    recv_message,
    send_message,
)

CHUNK_SIZE = 64 * 1024  # 64 KB
SERVER_ROOT = Path.cwd()  # 服务端共享目录


# ============================================================
# 服务端
# ============================================================
def _safe_path(root: Path, name: str) -> Path:
    """把用户请求的文件名解析成绝对路径，并阻止路径穿越。

    `../../etc/passwd` 这种请求会被拒绝。
    """
    target = (root / name).resolve()
    if not str(target).startswith(str(root.resolve())):
        raise ProtocolError(f"非法的文件路径：{name}")
    return target


def _handle_download(conn: socket.socket) -> None:
    """处理单个客户端的下载请求"""
    request = recv_message(conn)
    if request is None:
        return

    if request.get("type") != "get":
        send_message(conn, {"type": "error", "message": "只支持 get 请求"})
        return

    name = request.get("file", "")
    try:
        path = _safe_path(SERVER_ROOT, name)
    except ProtocolError as exc:
        send_message(conn, {"type": "error", "message": str(exc)})
        return

    if not path.is_file():
        send_message(conn, {"type": "error", "message": f"文件不存在：{name}"})
        return

    size = path.stat().st_size
    print(f"📤 开始发送 {name}（{human_size(size)}）")
    send_message(conn, {"type": "file", "name": path.name, "size": size})

    sent = 0
    try:
        with path.open("rb") as f:
            while chunk := f.read(CHUNK_SIZE):
                conn.sendall(chunk)
                sent += len(chunk)
    except OSError as exc:
        print(f"⚠️  发送中断：{exc}")
        return

    print(f"✅ {name} 发送完成，共 {human_size(sent)}")


def run_server(host: str, port: int) -> None:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen(16)
    print(f"🚀 文件服务已启动：{host}:{port}")
    print(f"   共享目录：{SERVER_ROOT}")

    try:
        while True:
            conn, addr = server.accept()
            print(f"➕ 客户端 {addr[0]}:{addr[1]}")
            try:
                _handle_download(conn)
            except (ProtocolError, OSError) as exc:
                print(f"⚠️  {addr} 处理失败：{exc}")
            finally:
                conn.close()
    except KeyboardInterrupt:
        print("\n🛑 关闭服务端")
    finally:
        server.close()


# ============================================================
# 客户端
# ============================================================
def _print_progress(done: int, total: int) -> None:
    if total <= 0:
        return
    percent = done / total
    bar_len = 30
    filled = int(bar_len * percent)
    bar = "█" * filled + "░" * (bar_len - filled)
    print(f"\r   [{bar}] {percent:6.1%}  {human_size(done)}/{human_size(total)}", end="", flush=True)


def run_client(host: str, port: int, filename: str, out_path: Path) -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(10)
    try:
        sock.connect((host, port))
    except OSError as exc:
        print(f"❌ 连接失败：{exc}")
        return 1

    try:
        send_message(sock, {"type": "get", "file": filename})
        reply = recv_message(sock)

        if reply is None:
            print("❌ 服务端无响应")
            return 1
        if reply.get("type") == "error":
            print(f"❌ {reply.get('message')}")
            return 1

        size = int(reply["size"])
        print(f"📥 开始接收 {reply['name']}（{human_size(size)}）")

        # 关键：按声明的长度精确读取，边读边写盘
        received = 0
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("wb") as f:
            while received < size:
                chunk = recv_exact(sock, min(CHUNK_SIZE, size - received))
                if not chunk:
                    break
                f.write(chunk)
                received += len(chunk)
                _print_progress(received, size)
        print()  # 进度条换行

        if received != size:
            print(f"⚠️  传输不完整：期望 {size} 字节，实收 {received} 字节")
            return 1

        print(f"✅ 已保存到 {out_path}（{human_size(received)}）")
        return 0

    except ProtocolError as exc:
        print(f"⚠️  协议错误：{exc}")
        return 1
    finally:
        sock.close()


# ============================================================
# 入口
# ============================================================
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="TCP 文件下载器")
    sub = parser.add_subparsers(dest="mode", required=True)

    p_serve = sub.add_parser("serve", help="启动文件服务端")
    p_serve.add_argument("--host", default="0.0.0.0")
    p_serve.add_argument("--port", type=int, default=9000)

    p_get = sub.add_parser("get", help="下载文件")
    p_get.add_argument("--host", default="127.0.0.1")
    p_get.add_argument("--port", type=int, default=9000)
    p_get.add_argument("--file", required=True, help="要下载的文件名（相对共享目录）")
    p_get.add_argument("--out", default=None, help="保存路径，默认同名")

    return parser


def main() -> int:
    args = build_parser().parse_args()

    if args.mode == "serve":
        run_server(args.host, args.port)
        return 0

    out_path = Path(args.out) if args.out else Path(Path(args.file).name)
    return run_client(args.host, args.port, args.file, out_path)


if __name__ == "__main__":
    sys.exit(main())
