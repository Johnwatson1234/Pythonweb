# 🕸️ Web 开发

对应笔记：[`docs/06-HTTP与Web基础.md`](../docs/06-HTTP与Web基础.md) ·
[`docs/07-数据库与ORM.md`](../docs/07-数据库与ORM.md)

## 目录

```
web/
├── README.md
├── http-notes/          # HTTP 抓包、接口调试练习
│   ├── README.md
│   └── api_practice.py
└── flask-todo/          # ★ 完整小项目：REST API + 前端页面
    ├── app.py
    ├── templates/index.html
    └── static/{style.css, app.js}
```

## flask-todo：我第一个前后端打通的项目

### 运行

```bash
pip install flask
python web/flask-todo/app.py
# 浏览器打开 http://127.0.0.1:5000
```

### 功能

- 添加 / 完成 / 删除待办
- 按「全部 / 未完成 / 已完成」筛选
- 底部实时统计

### API 设计（RESTful）

| 方法 | 路径 | 说明 | 成功状态码 |
|---|---|---|---|
| `GET` | `/api/todos` | 列出全部，支持 `?done=0/1` | 200 |
| `POST` | `/api/todos` | 新建，body `{"title": "..."}` | 201 |
| `GET` | `/api/todos/<id>` | 查询单条 | 200 |
| `PUT` | `/api/todos/<id>` | 更新 title / done | 200 |
| `DELETE` | `/api/todos/<id>` | 删除 | 204 |
| `GET` | `/api/stats` | 统计 | 200 |

### 用 curl 直接调接口

```bash
# 新建
curl -X POST http://127.0.0.1:5000/api/todos \
     -H "Content-Type: application/json" \
     -d '{"title": "学习 Flask"}'

# 列出未完成的
curl "http://127.0.0.1:5000/api/todos?done=0"

# 标记完成
curl -X PUT http://127.0.0.1:5000/api/todos/1 \
     -H "Content-Type: application/json" \
     -d '{"done": true}'

# 删除
curl -X DELETE http://127.0.0.1:5000/api/todos/1
```

### 这个项目让我搞清楚的问题

1. **为什么 POST 要返回 201 而不是 200？**
   201 表示「创建成功」，还能用 `Location` 头告诉客户端新资源在哪。
2. **`request.get_json()` 为什么返回 None？**
   因为没带 `Content-Type: application/json`。这是我最常踩的坑。
3. **DELETE 成功返回什么？**
   204 No Content，没有响应体。
4. **SQLite 没有布尔类型怎么办？**
   用 `0/1` 存，读出时 `bool()` 转换。
5. **XSS 怎么防？**
   前端用 `textContent` 而不是 `innerHTML` 插入用户内容。
6. **SQL 注入怎么防？**
   全部用 `?` 占位符参数化查询，绝不 f-string 拼 SQL。

### 已知不足（下一步改进）

- [ ] 没有用户系统，所有人共用一份待办
- [ ] 用 `sqlite3` 手写 SQL，可以换成 SQLAlchemy
- [ ] 没有分页，数据量大了会慢
- [ ] 没有写接口测试（计划用 pytest + Flask test_client）
