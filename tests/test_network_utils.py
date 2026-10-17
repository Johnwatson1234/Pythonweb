"""network/utils.py 的单元测试

这些测试验证的是「协议正确性」——也就是我在 docs/05 里反复强调的分帧逻辑。
用 socket.socketpair() 造一对内存中的已连接 socket，不需要真的开端口。

运行：
    pytest tests/test_network_utils.py -v
"""
from __future__ import annotations

import socket
import struct

import pytest
from utils import (
    HEADER_SIZE,
    MAX_MESSAGE_SIZE,
    ProtocolError,
    human_size,
    recv_exact,
    recv_message,
    send_message,
)


# ------------------------------------------------------------
# fixture：一对已连接的 socket
# ------------------------------------------------------------
@pytest.fixture
def sock_pair():
    a, b = socket.socketpair()
    yield a, b
    a.close()
    b.close()


# ------------------------------------------------------------
# send_message / recv_message 往返
# ------------------------------------------------------------
class TestMessageRoundTrip:
    def test_text(self, sock_pair):
        sender, receiver = sock_pair
        send_message(sender, {"type": "chat", "text": "你好，世界"})
        assert recv_message(receiver) == {"type": "chat", "text": "你好，世界"}

    def test_nested_structure(self, sock_pair):
        sender, receiver = sock_pair
        payload = {"a": [1, 2, 3], "b": {"c": None, "d": True}}
        send_message(sender, payload)
        assert recv_message(receiver) == payload

    def test_chinese_not_escaped(self, sock_pair):
        """ensure_ascii=False：中文按 UTF-8 原样传输，不会被转成 \\uXXXX

        JSON 字符串自带两个引号，所以 "中文" 的正文长度 = 2 + 3*2 = 8 字节。
        如果 ensure_ascii 没关，会变成 "\\u4e2d\\u6587"（14 字节）。
        """
        sender, receiver = sock_pair
        send_message(sender, "中文")
        header = recv_exact(receiver, HEADER_SIZE)
        (length,) = struct.unpack("!I", header)
        assert length == 8

        body = recv_exact(receiver, length)
        assert body == b'"\xe4\xb8\xad\xe6\x96\x87"'  # 引号 + UTF-8 的「中文」

    def test_multiple_messages_do_not_stick(self, sock_pair):
        """粘包的核心测试：连发 3 条，必须能拆回 3 条"""
        sender, receiver = sock_pair
        for i in range(3):
            send_message(sender, {"seq": i})

        for i in range(3):
            assert recv_message(receiver) == {"seq": i}

    def test_empty_payload(self, sock_pair):
        sender, receiver = sock_pair
        send_message(sender, {})
        assert recv_message(receiver) == {}

    def test_returns_none_on_closed_peer(self, sock_pair):
        sender, receiver = sock_pair
        sender.close()
        assert recv_message(receiver) is None


# ------------------------------------------------------------
# recv_exact
# ------------------------------------------------------------
class TestRecvExact:
    def test_reads_exact_amount(self, sock_pair):
        sender, receiver = sock_pair
        sender.sendall(b"0123456789")
        assert recv_exact(receiver, 4) == b"0123"
        assert recv_exact(receiver, 6) == b"456789"

    def test_returns_partial_when_peer_closes(self, sock_pair):
        sender, receiver = sock_pair
        sender.sendall(b"ab")
        sender.close()
        assert recv_exact(receiver, 10) == b"ab"

    def test_zero_size(self, sock_pair):
        _, receiver = sock_pair
        assert recv_exact(receiver, 0) == b""

    def test_negative_size_raises(self, sock_pair):
        _, receiver = sock_pair
        with pytest.raises(ProtocolError, match="非法的读取长度"):
            recv_exact(receiver, -1)


# ------------------------------------------------------------
# 异常路径
# ------------------------------------------------------------
class TestProtocolErrors:
    def test_oversized_message_rejected_on_send(self, sock_pair):
        sender, _ = sock_pair
        with pytest.raises(ProtocolError, match="消息过大"):
            send_message(sender, "x" * (MAX_MESSAGE_SIZE + 1))

    def test_oversized_length_header_rejected(self, sock_pair):
        """伪造一个超大长度头，接收方应拒绝而不是尝试分配内存"""
        sender, receiver = sock_pair
        sender.sendall(struct.pack("!I", MAX_MESSAGE_SIZE + 1))
        with pytest.raises(ProtocolError, match="长度头非法"):
            recv_message(receiver)

    def test_truncated_header_raises(self, sock_pair):
        sender, receiver = sock_pair
        sender.sendall(b"\x00\x00")  # 只有 2 字节，不足 4
        sender.close()
        with pytest.raises(ProtocolError, match="读取长度头时中断"):
            recv_message(receiver)

    def test_truncated_body_raises(self, sock_pair):
        sender, receiver = sock_pair
        sender.sendall(struct.pack("!I", 100) + b"short")
        sender.close()
        with pytest.raises(ProtocolError, match="读取正文时中断"):
            recv_message(receiver)

    def test_invalid_json_raises(self, sock_pair):
        sender, receiver = sock_pair
        body = b"not json"
        sender.sendall(struct.pack("!I", len(body)) + body)
        with pytest.raises(Exception):  # json.JSONDecodeError
            recv_message(receiver)


# ------------------------------------------------------------
# human_size
# ------------------------------------------------------------
class TestHumanSize:
    @pytest.mark.parametrize("value, expected", [
        (0, "0.0 B"),
        (512, "512.0 B"),
        (1024, "1.0 KB"),
        (1536, "1.5 KB"),
        (1024 ** 2, "1.0 MB"),
        (1024 ** 3, "1.0 GB"),
        (1024 ** 4, "1.0 TB"),
    ])
    def test_formats(self, value, expected):
        assert human_size(value) == expected
