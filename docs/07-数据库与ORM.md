# 07 · 数据库与 ORM

> 核心结论只有一条：**永远不要用字符串拼接 SQL。**

## 1. 关系型数据库的基本概念

| 概念 | 说明 |
|---|---|
| 表（Table） | 一类数据的集合，类似 Excel 的一个 sheet |
| 行（Row） | 一条记录 |
| 列（Column） | 字段，有固定类型 |
| 主键（Primary Key） | 唯一标识一行，通常自增 |
| 外键（Foreign Key） | 关联另一张表的主键 |
| 索引（Index） | 加速查询，但会拖慢写入、占空间 |

## 2. 基础 SQL

```sql
-- 建表
CREATE TABLE todo (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    title   TEXT    NOT NULL,
    done    INTEGER NOT NULL DEFAULT 0,
    created TEXT    NOT NULL
);

-- 增
INSERT INTO todo (title, done, created) VALUES ('学习 SQL', 0, '2025-01-01');

-- 查
SELECT id, title FROM todo WHERE done = 0 ORDER BY id DESC LIMIT 10;

-- 改
UPDATE todo SET done = 1 WHERE id = 1;

-- 删
DELETE FROM todo WHERE id = 1;

-- 统计
SELECT COUNT(*) FROM todo WHERE done = 0;
```

### 连接查询

```sql
-- 每个用户有多少条待办
SELECT u.name, COUNT(t.id) AS todo_count
FROM users u
LEFT JOIN todo t ON t.user_id = u.id
GROUP BY u.id
HAVING todo_count > 0;
```

## 3. SQL 注入：必须理解的攻击

假设这样拼 SQL：

```python
# ❌ 危险！
sql = f"SELECT * FROM users WHERE name = '{name}' AND pwd = '{pwd}'"
cursor.execute(sql)
```

攻击者输入 `name = "admin' --"`，SQL 变成：

```sql
SELECT * FROM users WHERE name = 'admin' --' AND pwd = '...'
```

`--` 之后全被注释掉，密码校验直接失效，**无需密码即可登录**。

### 正确写法：参数化查询

```python
# ✅ 参数用占位符，由数据库驱动负责转义
cursor.execute("SELECT * FROM users WHERE name = ? AND pwd = ?", (name, pwd))
```

参数化查询的原理是把「SQL 结构」和「数据」分开发给数据库，
数据永远不会被当成 SQL 语法解析，从根本上杜绝注入。

> 注：`?` 是 SQLite / MySQL 的占位符，PostgreSQL 用 `%s`。
> **占位符不能用来拼表名、列名**，那些只能用白名单校验。

## 4. sqlite3 标准库

```python
import sqlite3

# 连接（文件不存在会自动创建）
conn = sqlite3.connect("data/todo.db")
conn.row_factory = sqlite3.Row        # 让查询结果能按列名取值
cursor = conn.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS todo (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        done INTEGER NOT NULL DEFAULT 0
    )
""")
conn.commit()

# 插入并拿到自增 id
cursor.execute("INSERT INTO todo (title) VALUES (?)", ("写笔记",))
new_id = cursor.lastrowid
conn.commit()

# 查询
cursor.execute("SELECT * FROM todo WHERE done = ?", (0,))
for row in cursor.fetchall():
    print(row["id"], row["title"])

conn.close()
```

### 事务

```python
try:
    conn.execute("UPDATE account SET balance = balance - 100 WHERE id = 1")
    conn.execute("UPDATE account SET balance = balance + 100 WHERE id = 2")
    conn.commit()          # 两条都成功才提交
except Exception:
    conn.rollback()        # 任一步失败，全部回滚
    raise
```

**转账必须用事务**，否则可能出现「钱扣了但没到账」。

### 用 `with` 管理连接

```python
with sqlite3.connect("data/todo.db") as conn:
    conn.execute("INSERT INTO todo (title) VALUES (?)", ("x",))
    # 退出 with 自动 commit；抛异常则自动 rollback
```

## 5. ORM 是什么

ORM（Object-Relational Mapping）把「表」映射成「类」，把「行」映射成「对象」，
让我们用面向对象的方式操作数据库，不用手写 SQL。

```python
# 原生 SQL
cursor.execute("SELECT * FROM todo WHERE done = ?", (0,))
rows = cursor.fetchall()

# ORM（SQLAlchemy 风格）
todos = Todo.query.filter_by(done=False).all()
```

**优点**：可读性好、自动防注入、换数据库改动小。
**缺点**：复杂查询性能不易控制，容易写出 N+1 查询。

我的态度：**ORM 用于常规增删改查，复杂统计和性能敏感的查询写原生 SQL。**

## 6. N+1 查询问题

```python
# ❌ 1 次查用户 + N 次查每个用户的订单
for user in User.query.all():
    print(user.orders)      # 每次都触发一条新 SQL

# ✅ 用 join / 预加载，一次拿完
users = User.query.options(joinedload(User.orders)).all()
```

这是 ORM 最容易埋的性能坑。

## 7. 索引

```sql
CREATE INDEX idx_todo_done ON todo(done);
```

- **该建**：经常出现在 `WHERE`、`JOIN ON`、`ORDER BY` 的列
- **不该建**：很少查询的列、区分度极低的列（如性别）
- **代价**：插入/更新要同时维护索引，写入变慢，占用磁盘

用 `EXPLAIN QUERY PLAN` 可以看有没有走索引：

```sql
EXPLAIN QUERY PLAN SELECT * FROM todo WHERE done = 0;
```

---

## 踩坑记录

1. **忘了 `commit()`**：程序里查得到，重启后数据没了
2. **用 f-string 拼 SQL**：虽然只是练习，但习惯一旦养成很危险
3. **`sqlite3` 连接跨线程使用**：报 `SQLite objects created in a thread can only be used in that same thread`
4. **没建索引就查大表**：数据量上来后查询从毫秒变秒级

## 对应代码

- `web/flask-todo/app.py` —— 使用 `sqlite3` 实现完整的增删改查
