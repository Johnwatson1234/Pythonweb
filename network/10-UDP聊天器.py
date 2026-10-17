"""UDP 双向聊天器

【这个文件是我复习阶段补全的】
原始的两个练习脚本（05/06/08/09）只会「发一条就退出」，
完全体会不到 socket 编程的真实场景。这个版本把它做成了一个能真正聊天的程序。

它解决的三个问题：
    1. 既能发消息、又能收消息（用 settimeout 轮询，避免 recvfrom 永久阻塞）
    2. 能持续运行，而不是发一条就结束
    3. 有明确的退出指令

用法：
    # 终端 A
    python 10-UDP聊天器.py --port 8888

    # 终端 B
    python 10-UDP聊天器.py --port 9999 --peer 127.0.0.1:8888

然后两边都可以输入文字发送，输入 /quit 退出。
"""
from __future__ import annotations

import argparse
import socket
import sys

EXIT_COMMAND = "/quit"
BUFFER_SIZE = 1024
RECV_TIMEOUT = 0.5  # 秒，用于让 recv 不永久阻塞，从而能同时处理输入


def parse_peer(text: str) -> tuple[str, int]:
    """把 '127.0.0.1:8888' 解析成 (host, port)"""
    host, _, port = text.rpartition(":")
    if not host or not port.isdigit():
        raise argparse.ArgumentTypeError(f"对端地址格式应为 host:port，收到 {text!r}")
    return host, int(port)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="UDP 双向聊天器")
    parser.add_argument("--port", type=int, required=True, help="本机监听的端口")
    parser.add_argument(
        "--peer",
        type=parse_peer,
        default=None,
        help="对端地址，格式 host:port（不填则只能被动接收）",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()

    # 1) 创建 UDP 套接字
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    # 2) 绑定端口：接收方必须绑定
    sock.bind(("0.0.0.0", args.port))
    # 3) 设置超时：recvfrom 最多等 RECV_TIMEOUT 秒就抛 timeout，
    #    这样主循环才能回到 input() 去处理用户输入
    sock.settimeout(RECV_TIMEOUT)

    peer = args.peer
    print(f"✅ 已在 0.0.0.0:{args.port} 上监听")
    if peer:
        print(f"   默认发送目标：{peer[0]}:{peer[1]}")
    else:
        print("   未指定 --peer，收到对方第一条消息后会自动记住对方地址")
    print(f"   输入内容后回车发送，输入 {EXIT_COMMAND} 退出\n")

    try:
        while True:
            # ---------- ① 先尝试收消息（最多等 RECV_TIMEOUT 秒）----------
            try:
                data, addr = sock.recvfrom(BUFFER_SIZE)
                text = data.decode("utf-8")
                print(f"\r💬 [{addr[0]}:{addr[1]}] {text}")
                # 收到消息就记住对方地址，这样不用手动指定 --peer
                peer = addr
                print("你 > ", end="", flush=True)
            except socket.timeout:
                pass  # 没消息就继续往下走，去处理输入
            except UnicodeDecodeError:
                print("\r⚠️  收到无法用 UTF-8 解码的数据，已忽略")
                continue

            # ---------- ② 再处理用户输入 ----------
            try:
                message = input("你 > " if peer else "你(暂无目标) > ")
            except EOFError:
                break

            if not message.strip():
                continue
            if message.strip() == EXIT_COMMAND:
                print("👋 再见")
                break

            if peer is None:
                print("⚠️  还没有对端地址，请等待对方先发消息，或用 --peer 指定")
                continue

            # ---------- ③ 发送 ----------
            try:
                sock.sendto(message.encode("utf-8"), peer)
            except OSError as exc:
                print(f"⚠️  发送失败：{exc}")
    except KeyboardInterrupt:
        print("\n👋 收到 Ctrl+C，退出")
    finally:
        sock.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
