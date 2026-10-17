"""TCP 消息分帧工具

TCP 是「字节流」协议，不保留消息边界（俗称粘包）。
所以自定义协议时必须自己解决「一条消息从哪里开始、到哪里结束」。

这里用的方案是最经典也最通用的一种：

    ┌──────────────┬────────────────────────┐
    │ 4 字节长度头  │      N 字节正文         │
    │  (大端 uint) │   (UTF-8 编码的 JSON)  │
    └──────────────┴────────────────────────┘

为什么用 4 字节大端（struct 的 "!I"）：
    - 固定长度，接收方知道先读 4 字节
    - 大端（网络字节序）保证不同 CPU 架构之间解析一致
    - 最大可表示 4GB，实际够用

这个模块被 11/12/13 三个脚本共用，也是我写的第一个「被复用的工具模块」。
"""
from __future__ import annotations

import json
import socket
import struct
from typing import Any

HEADER_FORMAT = "!I"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)  # = 4

# 单条消息上限，防止恶意超长长度头导致内存爆炸
MAX_MESSAGE_SIZE = 16 * 1024 * 1024  # 16 MB


class ProtocolError(Exception):
    """协议层错误（长度非法、连接中断等）"""


def recv_exact(sock: socket.socket, size: int) -> bytes:
    """从 socket 精确读取 size 个字节。

    关键点：`sock.recv(n)` 只保证「最多返回 n 字节」，**不保证读满**。
    所以必须循环读取，直到凑够 size 为止。

    返回：读到的字节（可能少于 size，表示对端提前关闭连接）
    """
    if size < 0:
        raise ProtocolError(f"非法的读取长度：{size}")

    buffer = bytearray()
    while len(buffer) < size:
        chunk = sock.recv(size - len(buffer))
        if not chunk:
            break  # 对端关闭连接
        buffer.extend(chunk)
    return bytes(buffer)


def send_message(sock: socket.socket, payload: Any) -> None:
    """发送一条消息：4 字节长度头 + UTF-8 JSON 正文。

    用 `sendall` 而不是 `send`，因为 send 可能只发出去一部分。
    """
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if len(body) > MAX_MESSAGE_SIZE:
        raise ProtocolError(f"消息过大：{len(body)} 字节")

    header = struct.pack(HEADER_FORMAT, len(body))
    sock.sendall(header + body)


def recv_message(sock: socket.socket) -> Any | None:
    """接收一条消息。

    返回：
        解析后的对象；若对端已关闭连接，返回 None。
    抛出：
        ProtocolError —— 长度头非法或连接中途断开。
    """
    header = recv_exact(sock, HEADER_SIZE)
    if not header:
        return None  # 对端正常关闭
    if len(header) < HEADER_SIZE:
        raise ProtocolError("连接在读取长度头时中断")

    (length,) = struct.unpack(HEADER_FORMAT, header)
    if length > MAX_MESSAGE_SIZE:
        raise ProtocolError(f"长度头非法：{length}")

    body = recv_exact(sock, length)
    if len(body) < length:
        raise ProtocolError(f"连接在读取正文时中断（期望 {length}，实得 {len(body)}）")

    return json.loads(body.decode("utf-8"))


def human_size(num_bytes: float) -> str:
    """把字节数格式化成人类可读的形式，例如 1536 -> '1.5 KB'"""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(num_bytes) < 1024.0:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f} PB"
