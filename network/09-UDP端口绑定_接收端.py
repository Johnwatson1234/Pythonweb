# 1导入
# 2创建套接字
# 3绑定端口
# 4接受对方发送的数据
# 5解码数据
# 6输出显示
# 7关闭套接字
#
# 【补全说明】原始版只写到「创建套接字」就结束了，而且变量名拼错（udpscocket）。
#             复习时补全成可运行的接收端，并加上错误处理。
import socket

# ipv4 udp
udpsocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# 3、绑定端口：接收方必须绑定，否则别人不知道把数据发到哪
udpsocket.bind(("0.0.0.0", 8888))

print("接收端已启动，正在监听 0.0.0.0:8888 ...（Ctrl+C 退出）")

try:
    while True:
        # 4、接收数据（阻塞等待），recvfrom 返回 (字节数据, 对方地址)
        recv_data, sender_addr = udpsocket.recvfrom(1024)

        # 5、解码数据：收发双方必须用同一种编码，这里统一 UTF-8
        text = recv_data.decode("utf-8")

        # 6、输出显示
        print(f"来自 {sender_addr[0]}:{sender_addr[1]} 的消息：{text}")
except KeyboardInterrupt:
    print("\n收到退出信号")
finally:
    # 7、关闭套接字
    udpsocket.close()
