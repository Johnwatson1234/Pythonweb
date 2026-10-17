# Python & Web 学习笔记

> 从 Python 语法到网络编程，再到 Web 后端与自动化运维 —— 一个后端方向学习者的完整实践记录。

<p align="left">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img alt="Flask" src="https://img.shields.io/badge/Flask-3.x-000000?logo=flask&logoColor=white">
  <img alt="Socket" src="https://img.shields.io/badge/Socket-TCP%20%2F%20UDP-4B8BBE">
  <img alt="Tests" src="https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green">
</p>

---

## 👤 关于我

| | |
|---|---|
| **GitHub** | [@yuhang234](https://github.com/yuhang234) |
| **方向** | Python 后端开发 / 自动化运维 |
| **本仓库定位** | 学习过程的第一手笔记 + 可运行代码，**每个知识点都自己敲过、跑过、补过** |

这不是一份从网上抄下来的速查表。仓库里的每一行代码都是我跟着课程学习时**亲手写的**，
并在复习阶段做了**补全、重构和注释**——从「能跑」到「知道为什么能跑」，再到「怎么写得更好」。

---

## 📌 这个仓库有什么

- **成体系的学习笔记**（`docs/`）：不是零散片段，而是按知识依赖关系串起来的一条线，
  从语法 → 面向对象 → 并发 → 网络 → HTTP → Web → 数据库 → 测试，每篇都有「核心结论 + 代码 + 踩坑」。
- **可直接运行的代码**（`network/` `automation/` `web/`）：不是伪代码，`python xxx.py` 就能看到效果。
- **原始练习 + 改进版本对照**：同一功能保留「第一版」和「重构版」，
  能直观看到我从「能实现」到「写规范」的成长轨迹。
- **工程化实践**：`.gitignore`、`requirements.txt`、环境变量管理密钥、`pytest` 单元测试、类型注解。

---

## 🗂️ 目录结构

```
python-learning-notes/
├── README.md                    # 你正在看的这份
├── requirements.txt             # 依赖清单
├── .gitignore                   # 工程规范：忽略缓存 / 密钥 / 运行产物
│
├── docs/                        # 📖 学习笔记（核心）
│   ├── 00-学习路线.md            #   学习地图与时间线
│   ├── 01-Python基础语法.md      #   变量 / 流程 / 容器 / 推导式
│   ├── 02-面向对象与模块.md      #   类 / 继承 / 魔术方法 / 包管理
│   ├── 03-异常与文件IO.md        #   异常处理 / 编码 / 上下文管理器
│   ├── 04-并发编程.md            #   线程 / 进程 / 协程 / GIL
│   ├── 05-网络编程原理.md        #   TCP/UDP / 三次握手 / 粘包
│   ├── 06-HTTP与Web基础.md       #   请求响应 / 状态码 / 会话
│   ├── 07-数据库与ORM.md         #   SQL / SQLite / 事务 / 注入
│   ├── 08-测试与工程化.md        #   pytest / 日志 / 规范
│   └── 09-踩坑与复盘.md          #   我真实踩过的坑
│
├── python-basics/               # 🐍 基础练习
│   └── 07-Python编码解码.py      #   字符编码 encode / decode
│
├── network/                     # 🌐 网络编程（UDP / TCP 完整实现）
│   ├── README.md                #   模块说明 + 协议对比
│   ├── 03-创建UDPsocket.py
│   ├── 04-创建TCPsocket.py
│   ├── 05-UDP网络程序发送数据.py
│   ├── 06-UDP发送接收数据.py
│   ├── 08-UDP端口绑定_发送端.py
│   ├── 09-UDP端口绑定_接收端.py   #   ← 原始版（当时没写完）
│   ├── 10-UDP聊天器.py           #   ★ 补全：双向聊天 + 退出指令
│   ├── 11-TCP客户端.py
│   ├── 12-TCP服务端.py           #   ★ 补全：多客户端并发处理
│   └── 13-TCP文件下载器.py       #   ★ 补全：带进度与错误处理
│
├── automation/                  # ⚙️ 自动化运维
│   ├── README.md
│   ├── 01-yagmail发送邮件.py      #   原始版（已脱敏）
│   ├── 02-linux系统性能定时监控_发送邮件.py  # 原始版
│   ├── 03-系统监控告警_重构版.py  #   ★ 重构：配置外置 / 日志 / 优雅退出
│   └── log-sample.txt           #   真实运行输出样例
│
├── web/                         # 🕸️ Web 开发
│   ├── README.md
│   ├── http-notes/              #   HTTP 抓包与接口调试练习
│   └── flask-todo/              #   ★ 完整项目：待办清单 REST API + 前端页面
│       ├── app.py
│       ├── templates/index.html
│       └── static/
│
├── tests/                       # ✅ 单元测试
│   └── test_network_utils.py
│
└── tools/                       # 本地调试工具（不入库）
```

> ★ 标记 = 我在复习阶段补充完整 / 重构过的部分，也是我花时间最多的地方。

---

## 🗺️ 学习路线

```mermaid
graph LR
    A[Python 基础语法] --> B[面向对象 & 模块]
    B --> C[异常 / 文件 / 编码]
    C --> D[并发编程<br/>线程·进程·协程]
    C --> E[网络编程<br/>TCP·UDP·Socket]
    D --> F[自动化运维<br/>监控·告警]
    E --> G[HTTP 协议]
    G --> H[Web 框架<br/>Flask]
    H --> I[数据库 & ORM]
    I --> J[测试 & 工程化]
    F --> J
```

学习顺序背后的逻辑：**先把语言本身用熟 → 再理解程序之间怎么通信 → 然后才能写服务端。**

---

## ✨ 我做出来的东西（可运行）

### 1. UDP 聊天器 `network/10-UDP聊天器.py`

从原始的两个「只会发一条就退出」的脚本，补全成一个**双向、可循环、能优雅退出**的聊天程序。

```bash
# 终端 A（绑定 8888 端口）
python network/10-UDP聊天器.py --port 8888

# 终端 B（绑定 9999 端口，发给 A）
python network/10-UDP聊天器.py --port 9999 --peer 127.0.0.1:8888
```

**涉及的知识点**：`socket.bind` 端口绑定、`recvfrom` 阻塞接收、
`settimeout` 超时轮询实现「收消息的同时还能发消息」、退出指令设计。

### 2. TCP 并发服务端 `network/12-TCP服务端.py`

用 `threading` 让一个服务端同时服务多个客户端，并把每个连接的处理逻辑拆成独立函数。

**涉及的知识点**：`listen` / `accept`、`SO_REUSEADDR`、多线程、客户端断开检测、连接计数。

### 3. 系统监控告警 `automation/03-系统监控告警_重构版.py`

把原始脚本重构成**配置外置 + 日志分级 + 信号优雅退出 + 阈值可配**的版本。

**重构前后对比**（这也是我认为自己进步最大的地方）：

| 维度 | 原始版 | 重构版 |
|---|---|---|
| 密钥 | 硬编码在源码里（危险） | 读环境变量，`.env` 不入库 |
| 路径 | `C:\\` 写死 | `pathlib` + 跨平台 |
| 日志 | `print` + 追加写文件 | `logging`，分级 + 轮转 |
| 退出 | `while True` 只能 Ctrl+C | 捕获 `SIGINT`，优雅退出 |
| 阈值 | 写死在 `if` 里 | 集中配置，支持多级告警 |
| 编码 | GBK 乱码 | 统一 UTF-8 |

### 4. Flask 待办清单 `web/flask-todo/`

一个前后端能跑通的小项目：REST API + 原生 JS 页面，覆盖了 Web 开发的核心闭环。

```bash
pip install -r requirements.txt
python web/flask-todo/app.py
# 浏览器打开 http://127.0.0.1:5000
```

**涉及的知识点**：路由与 HTTP 方法、JSON 请求响应、模板渲染、状态码语义、
前后端分离思路、`fetch` 调用接口。

---

## 🚀 快速开始

```bash
git clone https://github.com/yuhang234/python-learning-notes.git
cd python-learning-notes

# 建议使用虚拟环境
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt

# 跑测试
pytest -v

# 跑网络示例（需要开两个终端）
python network/10-UDP聊天器.py --port 8888
```

> ⚠️ **密钥说明**：`automation/` 里的邮件脚本需要邮箱授权码。
> 请通过环境变量传入，**不要写进代码**：
>
> ```bash
> export MAIL_USER="your@163.com"
> export MAIL_AUTH_CODE="你的授权码"
> ```
>
> 仓库中所有历史硬编码密钥已移除，`.gitignore` 已屏蔽 `.env`。

---

## 📖 笔记一览

| 笔记 | 一句话总结 |
|---|---|
| [00-学习路线](docs/00-学习路线.md) | 我是按什么顺序学的，以及为什么 |
| [01-Python基础语法](docs/01-Python基础语法.md) | 容器类型的可变性与深浅拷贝是理解后续一切的前提 |
| [02-面向对象与模块](docs/02-面向对象与模块.md) | 类是把「数据 + 行为」打包，模块是把「一堆类」打包 |
| [03-异常与文件IO](docs/03-异常与文件IO.md) | 编码问题本质是「写入用 GBK、读取用 UTF-8」 |
| [04-并发编程](docs/04-并发编程.md) | IO 密集用线程/协程，CPU 密集用进程，GIL 决定了这一切 |
| [05-网络编程原理](docs/05-网络编程原理.md) | TCP 面向连接可靠，UDP 无连接快，粘包是 TCP 的必然结果 |
| [06-HTTP与Web基础](docs/06-HTTP与Web基础.md) | HTTP 就是「带格式的文本对话」，状态码是对话的结果 |
| [07-数据库与ORM](docs/07-数据库与ORM.md) | 参数化查询不是可选项，是防止注入的底线 |
| [08-测试与工程化](docs/08-测试与工程化.md) | 测试是为了让改代码这件事不再可怕 |
| [09-踩坑与复盘](docs/09-踩坑与复盘.md) | 我真实遇到的问题和排查过程 |

---

## 📈 学习过程中的自我要求

- [x] 每个知识点都要有**能跑的代码**，而不是只有概念
- [x] 每段代码都写注释，说明**为什么**这么写，而不只是「这行做了什么」
- [x] 复习时回头**重构**旧代码，把当时的将就改掉
- [x] 密钥、配置、代码分离
- [x] 关键函数补上**单元测试**
- [x] 记录踩过的坑，避免第二次掉进去

## 🎯 接下来要补的

- [ ] 异步 Web 框架（FastAPI）与 `async/await` 实战
- [ ] PostgreSQL / Redis，以及连接池
- [ ] Docker 容器化部署
- [ ] CI（GitHub Actions）自动跑测试
- [ ] 把「聊天器」升级成 WebSocket 版本

---

## 📄 License

MIT —— 笔记和代码都可以自由取用，如果能帮到你，点个 ⭐ 就是最好的鼓励。
