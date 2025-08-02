import socket
udpsocket = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)

# 绑定端口
udpsocket.bind(("192.168.1.105",8888))


udpsocket.sendto("你好吗？".encode(),("192.168.1.101", 8080))


udpsocket.close()

