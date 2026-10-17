# 导入psutil
# 循环，每隔一段时间进行一次
import os

import psutil
import yagmail
import datetime

# ⚠️ 安全说明：授权码已从源码中移除，改读环境变量
MAIL_USER = os.environ.get("MAIL_USER")
MAIL_AUTH_CODE = os.environ.get("MAIL_AUTH_CODE")
MAIL_HOST = os.environ.get("MAIL_HOST", "smtp.163.com")
MAIL_TO = os.environ.get("MAIL_TO")



# 定义了linux_monitor() 实现监控
def linux_monitor(time):
    # 2、定义变量保存CPU的使用率
    # 每隔5秒
    cpu_per = psutil.cpu_percent(interval=time)

    # 3、定义变量保存内存信息
    memory_info = psutil.virtual_memory()

    # 4、定义变量保存硬盘的信息
    disk_info = psutil.disk_usage("C:\\")

    # 5、定义变量保存网络的信息
    net_info = psutil.net_io_counters()

    # 获取系统当前时间
    current_time = datetime.datetime.now().strftime("%F %T")

    # 6、拼接字符串显示
    log_str = "|-------------------|------------|-------------|-------------|----------------------------|\n"
    log_str += "|      监控时间      |  CPU使用率  |   内存使用率  |   硬盘使用率  |          网络收发量          |\n"
    log_str += "|                   | (共%d核CPU)  |  (总计%dG内存) | (总计%dG硬盘)|                            |\n" % (
    psutil.cpu_count(logical=False), memory_info.total / 1024 / 1024 / 1024, disk_info.total / 1024 / 1024 / 1024)
    log_str += "|-------------------    |------------|-------------|-------------|----------------------------|\n"
    log_str += "|%s|    %s%%   |    %s%%    |    %s%%    |   收:%s/发:%s  |\n" % (
    current_time, cpu_per, memory_info.percent, disk_info.percent, net_info.bytes_recv, net_info.bytes_sent)
    log_str += "|-------------------|------------|-------------|-------------|----------------------------|\n"
    print(log_str)

    # 7、保存监控信息到日志文件
    #    注：原版没写 encoding，Windows 下默认 GBK，在 Linux 读会乱码
    #        （见 automation/log-sample.txt 和 docs/09-踩坑与复盘.md）
    #        重构版 03-系统监控告警_重构版.py 已修复
    f = open("log.txt", "a")
    f.write(log_str + "\n\n")
    f.close()

    # cpu 操作80%发送
    if cpu_per > 5 or memory_info.percent > 90:
        # 发送邮件
        obj = yagmail.SMTP(user=MAIL_USER, password=MAIL_AUTH_CODE, host=MAIL_HOST)
        # 发送邮件
        obj.send(MAIL_TO, 'subject', log_str)


# main() 启动定时监控
def main():
    """程序的入口"""
    while True:
        linux_monitor(5)


# 启动
if __name__ == '__main__':
    main()

