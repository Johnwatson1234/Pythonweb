# 1导入
# 2创建套接字
# 3发送数据
# 4接受数据
# 5解码数据
# 7关闭
# 6显示数据
import socket
udpsocket = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
udpsocket.sendto("你好吗？".encode(),("192.168.1.101", 8080))
recvdata = udpsocket.recvfrom(1024)
# print(recvdata)
print("来自：",recvdata[1],"的消息是：",recvdata[0])

