"""TCP 并发服务端

【复习阶段补全 —— 这是我在网络编程里花时间最多的文件】
它解决了一个「一个服务端同时服务多个客户端」的问题，用的是「一连接一线程」模型。

涉及的知识点：
    1. SO_REUSEADDR  —— 解决重启时 "Address already in use"
    2. listen / accept —— 监听队列 + 阻塞接受连接
    3. 多线程        —— 每个客户端一个线程，互不阻塞（IO 密集，适合线程）
    4. 连接生命周期   —— 客户端断开时 recv 返回空，要正确清理
    5. 共享状态加锁   —— 客户端列表被多个线程读写，需要 Lock

用法：
    python 12-TCP服务端.py --port 8888
"""
from __future__ import annotations

import argparse
import socket
import sys
import threading
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from utils import ProtocolError, recv_message, send_message  # noqa: E402


class ChatServer:
    """极简 TCP 聊天服务端：把消息广播给所有在线客户端"""

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port
        # clients 会被多个线程读写，必须用锁保护
        self._lock = threading.Lock()
        self._clients: dict[socket.socket, str] = {}
        self._server: socket.socket | None = None

    # ---------------- 生命周期 ----------------
    def start(self) -> None:
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # 关键：允许复用 TIME_WAIT 状态的端口，否则 Ctrl+C 后无法立刻重启
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self.host, self.port))
        server.listen(128)  # 等待队列长度
        self._server = server
        print(f"🚀 服务端已启动，监听 {self.host}:{self.port}（Ctrl+C 退出）")

        try:
            while True:
                # accept 会阻塞，直到有客户端连进来
                conn, addr = server.accept()
                conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                print(f"➕ 新连接：{addr[0]}:{addr[1]}")

                # 每个连接开一个线程处理，主线程继续 accept 下一个
                threading.Thread(
                    target=self._handle_client,
                    args=(conn, addr),
                    daemon=True,
                ).start()
        except KeyboardInterrupt:
            print("\n🛑 收到 Ctrl+C，正在关闭...")
        finally:
            self._shutdown()

    def _shutdown(self) -> None:
        with self._lock:
            for conn in list(self._clients):
                try:
                    conn.close()
                except OSError:
                    pass
            self._clients.clear()

        if self._server:
            self._server.close()
        print("✅ 服务端已关闭")

    # ---------------- 单连接处理 ----------------
    def _handle_client(self, conn: socket.socket, addr: tuple[str, int]) -> None:
        name = f"{addr[0]}:{addr[1]}"
        try:
            while True:
                try:
                    msg = recv_message(conn)
                except ProtocolError as exc:
                    print(f"⚠️  {name} 协议错误：{exc}")
                    break

                if msg is None:
                    break  # 对端关闭连接

                kind = msg.get("type")

                if kind == "join":
                    name = msg.get("name") or name
                    with self._lock:
                        self._clients[conn] = name
                    print(f"👤 {name} 加入，当前在线 {self._online_count()}")
                    send_message(conn, {
                        "type": "system",
                        "message": f"欢迎 {name}！当前在线 {self._online_count()} 人",
                    })
                    self._broadcast(
                        {"type": "system", "message": f"{name} 加入了聊天室"},
                        exclude=conn,
                    )

                elif kind == "chat":
                    text = msg.get("text", "")
                    stamp = datetime.now().strftime("%H:%M:%S")
                    print(f"[{stamp}] {name}: {text}")
                    self._broadcast(
                        {"type": "chat", "from": name, "text": text, "time": stamp},
                        exclude=conn,
                    )
                    # 给发送者一个回执，让客户端知道消息已送达
                    send_message(conn, {"type": "system", "message": "已发送"})

                elif kind == "leave":
                    break

                else:
                    send_message(conn, {"type": "system", "message": f"未知消息类型：{kind}"})

        except (ConnectionResetError, OSError) as exc:
            print(f"⚠️  {name} 连接异常：{exc}")
        finally:
            with self._lock:
                was_online = self._clients.pop(conn, None) is not None
                remaining = len(self._clients)
            conn.close()
            print(f"➖ {name} 断开，当前在线 {remaining}")
            if was_online:
                # 通知还在线的其他人：某人离开了
                self._broadcast({"type": "system", "message": f"{name} 离开了聊天室"})

    # ---------------- 工具方法 ----------------
    def _online_count(self) -> int:
        with self._lock:
            return len(self._clients)

    def _broadcast(self, payload: dict, exclude: socket.socket | None = None) -> None:
        """把消息发给所有客户端（可排除发送者自己）

        注意：这里不持有锁去 send，而是先复制一份列表，
        否则某个慢客户端会阻塞住整个广播过程。
        """
        with self._lock:
            targets = [(c, n) for c, n in self._clients.items() if c is not exclude]

        dead: list[socket.socket] = []
        for client, _ in targets:
            try:
                send_message(client, payload)
            except OSError:
                dead.append(client)

        if dead:
            with self._lock:
                for c in dead:
                    self._clients.pop(c, None)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="TCP 并发聊天服务端")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址（0.0.0.0 = 所有网卡）")
    parser.add_argument("--port", type=int, default=8888, help="监听端口")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    ChatServer(args.host, args.port).start()
    return 0


if __name__ == "__main__":
    sys.exit(main())
