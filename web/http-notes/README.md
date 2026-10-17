# HTTP 抓包与接口调试练习

对应笔记：[`docs/06-HTTP与Web基础.md`](../../docs/06-HTTP与Web基础.md)

## 为什么要练这个

学 socket 的时候我是「自己造协议」，学 HTTP 的时候要反过来：
**看懂别人定好的协议**。最快的方式就是亲手抓一次包。

## 三种抓包方式

### 1. `curl -v`：命令行看原始报文

```bash
curl -v https://httpbin.org/get
```

输出里 `>` 开头的是请求，`<` 开头的是响应。能直接看到请求行、
请求头、状态行、响应头——这就是 HTTP 的真面目。

### 2. 浏览器开发者工具（F12）

- **Network 面板**：看每个请求的 URL、方法、状态码、耗时
- **Request Headers / Response Headers**：看头信息
- **Payload**：看请求体
- 右键 → Copy as cURL：可以把浏览器请求直接搬到命令行复现

### 3. Python `requests`

`api_practice.py` 就是用 requests 把各种请求场景跑一遍。

## `api_practice.py` 覆盖的场景

| 序号 | 场景 | 学到的点 |
|---|---|---|
| 1 | GET 带 query 参数 | 参数会被编码进 URL |
| 2 | POST 发 JSON | `Content-Type: application/json` |
| 3 | POST 提交表单 | `application/x-www-form-urlencoded` |
| 4 | 自定义请求头 | 请求头就是键值对 |
| 5 | 触发 404 / 500 | `raise_for_status()` 的用法 |
| 6 | 超时 | **不设 timeout 可能永久卡住** |
| 7 | Session | Cookie 自动携带，模拟登录态 |

运行：

```bash
pip install requests
python web/http-notes/api_practice.py
```

## 我在这里学到的三件事

1. **HTTP 就是文本协议**。看懂原始报文之后，所有框架的「魔法」都不神秘了。
2. **`Content-Type` 决定了服务端怎么解析 body**。
   同样是 POST，发 JSON 和发表单，后端处理方式完全不同。
3. **一定要设 timeout**。我在写爬接口的小脚本时忘了设，
   对端不响应时程序直接卡死，还以为是代码逻辑有问题。

## 推荐练习地址

- [httpbin.org](https://httpbin.org) —— 把请求原样回显，学习首选
- [jsonplaceholder.typicode.com](https://jsonplaceholder.typicode.com) —— 假的 REST API，可以练 CRUD
