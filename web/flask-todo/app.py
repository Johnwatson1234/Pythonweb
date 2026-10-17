"""待办清单 —— Flask + SQLite 完整小项目

【这是我第一个把前后端串起来的项目】
目标不是做得多花哨，而是把 Web 开发的核心闭环走通一遍：

    浏览器 → HTTP 请求 → Flask 路由 → 数据库 → JSON 响应 → 前端渲染

涉及的知识点：
    1. 路由与 HTTP 方法（GET / POST / PUT / DELETE）
    2. RESTful 风格的 URL 设计
    3. request.get_json() 与 jsonify()
    4. 正确的状态码（201 创建成功 / 404 不存在 / 400 参数错误）
    5. SQLite 参数化查询（防注入）
    6. 模板渲染（render_template）
    7. 统一错误处理
    8. 配置从环境变量读取

运行：
    pip install flask
    python web/flask-todo/app.py
    浏览器打开 http://127.0.0.1:5000

API：
    GET    /api/todos            列出全部
    POST   /api/todos            新建        body: {"title": "..."}
    GET    /api/todos/<id>       查询单个
    PUT    /api/todos/<id>       更新        body: {"title": "...", "done": true}
    DELETE /api/todos/<id>       删除
    GET    /api/stats            统计
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from pathlib import Path

from flask import Flask, g, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("TODO_DB_PATH", BASE_DIR / "data" / "todo.db"))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "dev-only-change-me")
# 让 JSON 里的中文按原样输出，而不是转成 \uXXXX
# 注意：Flask 2.3 起旧的 app.config["JSON_AS_ASCII"] 已废弃，改用 app.json
app.json.ensure_ascii = False


# ============================================================
# 数据库
# ============================================================
SCHEMA = """
CREATE TABLE IF NOT EXISTS todo (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT    NOT NULL,
    done       INTEGER NOT NULL DEFAULT 0,
    created_at TEXT    NOT NULL,
    updated_at TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_todo_done ON todo(done);
"""


def get_db() -> sqlite3.Connection:
    """获取当前请求的数据库连接（每个请求一个，请求结束自动关闭）"""
    if "db" not in g:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row  # 允许按列名取值：row["title"]
        conn.executescript(SCHEMA)
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(exception=None) -> None:  # noqa: ANN001, ARG001
    db = g.pop("db", None)
    if db is not None:
        db.close()


def row_to_dict(row: sqlite3.Row) -> dict:
    """把数据库行转成前端友好的 JSON 结构"""
    return {
        "id": row["id"],
        "title": row["title"],
        "done": bool(row["done"]),  # SQLite 没有布尔类型，用 0/1 存
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


# ============================================================
# 页面
# ============================================================
@app.get("/")
def index():
    """渲染前端页面"""
    return render_template("index.html")


# ============================================================
# API
# ============================================================
@app.get("/api/todos")
def list_todos():
    """列出全部待办，支持 ?done=0 / ?done=1 过滤"""
    done = request.args.get("done")

    # ⚠️ 关键：用参数化查询，绝不字符串拼接
    sql = "SELECT * FROM todo"
    params: tuple = ()
    if done in {"0", "1"}:
        sql += " WHERE done = ?"
        params = (int(done),)
    sql += " ORDER BY done ASC, id DESC"

    rows = get_db().execute(sql, params).fetchall()
    return jsonify([row_to_dict(r) for r in rows])


@app.post("/api/todos")
def create_todo():
    """新建待办"""
    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"error": "请求体必须是 JSON，且 Content-Type 为 application/json"}), 400

    title = (payload.get("title") or "").strip()
    if not title:
        return jsonify({"error": "title 不能为空"}), 400
    if len(title) > 200:
        return jsonify({"error": "title 最长 200 字符"}), 400

    now = datetime.now().isoformat(timespec="seconds")
    db = get_db()
    cursor = db.execute(
        "INSERT INTO todo (title, done, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (title, 0, now, now),
    )
    db.commit()

    row = db.execute("SELECT * FROM todo WHERE id = ?", (cursor.lastrowid,)).fetchone()
    # 201 Created：创建成功，并在 Location 头里给出新资源地址
    return jsonify(row_to_dict(row)), 201, {"Location": f"/api/todos/{cursor.lastrowid}"}


@app.get("/api/todos/<int:todo_id>")
def get_todo(todo_id: int):
    row = get_db().execute("SELECT * FROM todo WHERE id = ?", (todo_id,)).fetchone()
    if row is None:
        return jsonify({"error": f"id={todo_id} 的待办不存在"}), 404
    return jsonify(row_to_dict(row))


@app.put("/api/todos/<int:todo_id>")
def update_todo(todo_id: int):
    """部分更新：只传 title 或只传 done 都可以"""
    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"error": "请求体必须是 JSON"}), 400

    db = get_db()
    row = db.execute("SELECT * FROM todo WHERE id = ?", (todo_id,)).fetchone()
    if row is None:
        return jsonify({"error": f"id={todo_id} 的待办不存在"}), 404

    title = payload.get("title", row["title"])
    if not isinstance(title, str) or not title.strip():
        return jsonify({"error": "title 不能为空"}), 400

    done = int(bool(payload.get("done", row["done"])))
    now = datetime.now().isoformat(timespec="seconds")

    db.execute(
        "UPDATE todo SET title = ?, done = ?, updated_at = ? WHERE id = ?",
        (title.strip(), done, now, todo_id),
    )
    db.commit()

    row = db.execute("SELECT * FROM todo WHERE id = ?", (todo_id,)).fetchone()
    return jsonify(row_to_dict(row))


@app.delete("/api/todos/<int:todo_id>")
def delete_todo(todo_id: int):
    db = get_db()
    cursor = db.execute("DELETE FROM todo WHERE id = ?", (todo_id,))
    db.commit()

    if cursor.rowcount == 0:
        return jsonify({"error": f"id={todo_id} 的待办不存在"}), 404
    # 204 No Content：删除成功，没有响应体
    return "", 204


@app.get("/api/stats")
def stats():
    db = get_db()
    total = db.execute("SELECT COUNT(*) AS c FROM todo").fetchone()["c"]
    done = db.execute("SELECT COUNT(*) AS c FROM todo WHERE done = 1").fetchone()["c"]
    return jsonify({"total": total, "done": done, "pending": total - done})


# ============================================================
# 统一错误处理
# ============================================================
@app.errorhandler(404)
def not_found(error):  # noqa: ANN001, ARG001
    if request.path.startswith("/api/"):
        return jsonify({"error": "接口不存在"}), 404
    return render_template("index.html"), 404


@app.errorhandler(500)
def server_error(error):  # noqa: ANN001, ARG001
    return jsonify({"error": "服务器内部错误"}), 500


if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    port = int(os.environ.get("FLASK_PORT", 5000))
    print(f"🚀 待办清单启动中 → http://127.0.0.1:{port}")
    print(f"   数据库：{DB_PATH}")
    app.run(host="0.0.0.0", port=port, debug=debug)
