# 06 · HTTP 与 Web 基础

> 学完 socket 之后再看 HTTP，会发现它其实就是**一套规定了格式的文本对话**。

## 1. 一个 HTTP 请求长什么样

```
GET /index.html HTTP/1.1          ← 请求行：方法 + 路径 + 版本
Host: www.example.com             ← 请求头
User-Agent: curl/8.0
Accept: text/html
                                  ← 空行分隔
（请求体，GET 一般没有）
```

响应：

```
HTTP/1.1 200 OK                   ← 状态行
Content-Type: text/html; charset=utf-8
Content-Length: 12
                                  ← 空行
Hello World!                      ← 响应体
```

**用 `telnet` 或 `curl -v` 就能看到原始报文**，这是理解 HTTP 最快的方式：

```bash
curl -v https://httpbin.org/get
```

## 2. 请求方法

| 方法 | 用途 | 幂等 | 有请求体 |
|---|---|---|---|
| `GET` | 获取资源 | ✅ | 一般没有 |
| `POST` | 创建资源 | ❌ | ✅ |
| `PUT` | 全量更新 | ✅ | ✅ |
| `PATCH` | 部分更新 | ❌ | ✅ |
| `DELETE` | 删除 | ✅ | 一般没有 |

**幂等** = 执行多次和执行一次效果相同。所以「转账」不能用 `GET`，
否则刷新页面就会重复转账。

## 3. 状态码

| 区间 | 含义 | 常见 |
|---|---|---|
| 2xx | 成功 | `200 OK`、`201 Created`、`204 No Content` |
| 3xx | 重定向 | `301` 永久、`302` 临时、`304 Not Modified` |
| 4xx | **客户端错** | `400` 参数错、`401` 未认证、`403` 无权限、`404` 不存在、`429` 限流 |
| 5xx | **服务端错** | `500` 内部错误、`502` 网关错、`503` 不可用 |

区分 401 和 403：**401 是「你是谁我不知道」，403 是「我知道你是谁，但你不许进」。**

## 4. 常见请求头 / 响应头

| Header | 作用 |
|---|---|
| `Content-Type` | 请求体的类型，如 `application/json`、`multipart/form-data` |
| `Content-Length` | 请求体长度（和 TCP 长度头同一个思路） |
| `Cookie` / `Set-Cookie` | 传递会话标识 |
| `Authorization` | 携带 token，如 `Bearer xxx` |
| `Cache-Control` | 缓存策略 |
| `Accept-Encoding` | 客户端支持的压缩方式 |

## 5. Cookie / Session / Token

- **HTTP 是无状态的**：服务端默认不记得你是谁，每个请求都是全新的。
- **Cookie**：服务端 `Set-Cookie`，浏览器存下来，之后每次请求自动带上。
- **Session**：Cookie 里只存一个 `session_id`，真正的用户数据放在服务端。
- **Token（JWT）**：用户数据签名后放在客户端，服务端不用存，但**注销比较麻烦**。

```python
# requests 里维持会话（自动带 Cookie）
import requests

s = requests.Session()
s.post("http://example.com/login", data={"user": "a", "pwd": "b"})
r = s.get("http://example.com/profile")   # 已登录状态
```

## 6. 用 requests 发请求

```python
import requests

# GET 带参数
r = requests.get("https://httpbin.org/get", params={"q": "python"}, timeout=5)
print(r.status_code)
print(r.json())

# POST 发 JSON
r = requests.post(
    "https://httpbin.org/post",
    json={"name": "yh"},
    headers={"Authorization": "Bearer token"},
    timeout=5,
)
r.raise_for_status()      # 4xx/5xx 直接抛异常，比手动判断状态码简洁

# 上传文件
with open("a.txt", "rb") as f:
    r = requests.post("https://httpbin.org/post", files={"file": f})
```

**一定要设 `timeout`**，否则对端不响应时程序会永久卡住。

## 7. RESTful 风格

核心思想：**用 URL 表示资源，用 HTTP 方法表示操作。**

| 操作 | 传统写法 | REST 写法 |
|---|---|---|
| 查列表 | `GET /getUserList` | `GET /users` |
| 查单个 | `GET /getUser?id=1` | `GET /users/1` |
| 新建 | `POST /addUser` | `POST /users` |
| 更新 | `POST /updateUser` | `PUT /users/1` |
| 删除 | `POST /deleteUser` | `DELETE /users/1` |

我的 `web/flask-todo/` 就是按这个风格写的。

## 8. 前后端交互：JSON

现代 Web 前后端基本都用 JSON 通信：

```javascript
// 前端：用 fetch 调接口
const res = await fetch("/api/todos", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ title: "学习 Flask" }),
});
const data = await res.json();
```

```python
# 后端：Flask 接收并返回 JSON
@app.post("/api/todos")
def create_todo():
    payload = request.get_json()
    ...
    return jsonify(todo), 201
```

**注意 `Content-Type: application/json` 必须带**，否则 Flask 的 `get_json()`
拿不到数据（这是我在 `web/flask-todo/` 里真实踩过的坑）。

## 9. 跨域 CORS

浏览器出于安全策略，默认禁止页面请求**不同源**（协议+域名+端口任一不同）的接口。
解决办法是服务端返回 CORS 头：

```
Access-Control-Allow-Origin: *
Access-Control-Allow-Methods: GET, POST, PUT, DELETE
```

Flask 里用 `flask-cors` 扩展最省事。

---

## 踩坑记录

1. **`get_json()` 返回 None**：前端没设 `Content-Type: application/json`
2. **中文返回乱码**：Flask 返回时没设 `ensure_ascii=False` 或响应头编码不对
3. **没设 `timeout`**：requests 卡死，还以为是代码逻辑问题
4. **混淆 401 和 403**：前端跳转登录页的逻辑写错了
5. **跨域报错**：本地 `127.0.0.1:5000` 调 `localhost:8000` 也算跨域

## 对应代码

- `web/http-notes/` —— 抓包与接口调用练习
- `web/flask-todo/` —— ★ 完整 REST API + 前端项目
