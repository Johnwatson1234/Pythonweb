import os

import yagmail

# 链接邮箱服务器
# user@126.com 发件人邮箱
# 1234 发件人邮箱授权码（授权码，注意不是邮箱密码）
# smtp.126.com 网易126邮箱发件服务器
#
# ⚠️ 安全说明（2025-XX 修订）：
# 授权码曾被我硬编码在这个文件里并提交到了公开仓库，这是很严重的错误。
# 现已改为从环境变量读取，源码中不再出现任何真实凭据。
# 使用前请先设置：
#   export MAIL_USER="your@163.com"
#   export MAIL_AUTH_CODE="你的授权码"
MAIL_USER = os.environ.get("MAIL_USER")
MAIL_AUTH_CODE = os.environ.get("MAIL_AUTH_CODE")
MAIL_HOST = os.environ.get("MAIL_HOST", "smtp.163.com")
MAIL_TO = os.environ.get("MAIL_TO")

if not (MAIL_USER and MAIL_AUTH_CODE):
    raise RuntimeError("请先设置环境变量 MAIL_USER 和 MAIL_AUTH_CODE（参考 .env.example）")

yag = yagmail.SMTP(user=MAIL_USER, password=MAIL_AUTH_CODE, host=MAIL_HOST)

# 邮箱正文
contents = ['This is the body, and here is just text http://somedomain/image.png',
            'You can find an audio file attached.', '/local/path/song.mp3']

# 发送邮件
# taaa@126.com 收件人邮箱
# subject 邮件主题
yag.send(MAIL_TO, 'subject', contents)
