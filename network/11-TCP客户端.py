"""TCP 客户端

【复习阶段补全】
跟 05/06 的 UDP 练习对应，但走 TCP 协议：
    创建 socket → connect（三次握手）→ 收发 → close

这里额外引入了一个「接收线程」：
    主线程负责 input() 读用户输入并发送，
    后台守护线程负责 recv() 并打印。
这样服务端主动推送的消息（比如别人发言）能立刻看到，
而不是卡在 input() 上收不到——这正是「IO 密集用多线程」的典型场景。

用法：
    python 11-TCP客户端.py --host 127.0.0.1 --port 8888 --name 小明
"""
from __future__ import annotations

import argparse
import socket
import sys
import threading
from pathlib import Path

# 允许直接 `python 11-TCP客户端.py` 运行时也能 import 到同目录的 utils
sys.path.insert(0, str(Path(__file__).resolve().parent))

from utils import ProtocolError, recv_message, send_message  # noqa: E402

_stop = threading.Event()


def receiver_loop(sock: socket.socket) -> None:
    """后台线程：持续接收服务端消息"""
    try:
        while not _stop.is_set():
            msg = recv_message(sock)
            if msg is None:
                print("\n⚠️  服务端已关闭连接")
                break
            kind = msg.get("type")
            if kind == "system":
                print(f"\r🔔 {msg.get('message')}\n你 > ", end="", flush=True)
            else:
                print(f"\r💬 [{msg.get('from', '?')}] {msg.get('text', msg)}\n你 > ", end="", flush=True)
    except ProtocolError as exc:
        print(f"\r⚠️  协议错误：{exc}")
    except OSError:
        pass  # socket 已被主线程关闭
    finally:
        _stop.set()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="TCP 客户端")
    parser.add_argument("--host", default="127.0.0.1", help="服务端地址")
    parser.add_argument("--port", type=int, default=8888, help="服务端端口")
    parser.add_argument("--name", default="匿名用户", help="昵称，会显示在服务端")
    return parser


def main() -> int:
    args = build_parser().parse_args()

    # 1) 创建 TCP 套接字
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.settimeout(5)

    try:
        # 2) 连接服务端（这里会发生 TCP 三次握手）
        client.connect((args.host, args.port))
    except (ConnectionRefusedError, socket.timeout, OSError) as exc:
        print(f"❌ 连接 {args.host}:{args.port} 失败：{exc}")
        return 1

    print(f"✅ 已连接到 {args.host}:{args.port}（输入 /quit 退出）")
    client.settimeout(None)

    # 3) 启动接收线程
    threading.Thread(target=receiver_loop, args=(client,), daemon=True).start()

    try:
        # 4) 发送加入消息
        send_message(client, {"type": "join", "name": args.name})

        # 5) 主线程循环：读输入 → 发送
        while not _stop.is_set():
            try:
                text = input("你 > ")
            except EOFError:
                break

            if not text.strip():
                continue
            if text.strip() in {"/quit", "quit", "exit"}:
                send_message(client, {"type": "leave", "name": args.name})
                print("👋 已断开")
                break

            send_message(client, {"type": "chat", "name": args.name, "text": text})

    except ProtocolError as exc:
        print(f"⚠️  协议错误：{exc}")
    except KeyboardInterrupt:
        print("\n👋 收到 Ctrl+C")
    finally:
        _stop.set()
        # 6) 关闭套接字
        client.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
