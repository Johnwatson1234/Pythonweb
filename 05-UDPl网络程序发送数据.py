# 1 导入模块
# 2 创建套接字
# 3 发送数据
# 4 关闭套接字

import socket
updsocket = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
updsocket.sendto("helloworld".encode(),("192.168.1.101",8080))
updsocket.close()