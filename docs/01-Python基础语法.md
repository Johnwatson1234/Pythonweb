# 01 · Python 基础语法

> 这一篇不讲「什么是变量」这种查文档就能看到的东西，
> 只记我自己写代码时真正会绊住我的点。

## 1. 变量本质是「名字贴在对象上」

```python
a = [1, 2, 3]
b = a          # b 和 a 指向同一个列表对象，不是复制！
b.append(4)
print(a)       # [1, 2, 3, 4]
```

Python 里 `=` 是**绑定名字**，不是拷贝值。这是后面「浅拷贝 / 深拷贝」问题的根源。

### 浅拷贝 vs 深拷贝

```python
import copy

nested = [[1, 2], [3, 4]]

shallow = copy.copy(nested)       # 只复制外层，内层还是同一个对象
deep    = copy.deepcopy(nested)   # 递归复制，完全独立

shallow[0].append(99)
print(nested)   # [[1, 2, 99], [3, 4]]  ← 原始数据被改了
print(deep)     # [[1, 2], [3, 4]]      ← 不受影响
```

**结论**：只处理一维数据用 `copy()` / 切片 `[:]` 就够；嵌套结构一定要 `deepcopy()`。

## 2. 可变类型与不可变类型

| 类型 | 可变 | 能否作 dict 的 key |
|---|---|---|
| `int` / `float` / `str` / `tuple` | ❌ 不可变 | ✅ 可以 |
| `list` / `dict` / `set` | ✅ 可变 | ❌ 不可以 |

```python
d = {}
d[(1, 2)] = "ok"        # ✅ tuple 可哈希
d[[1, 2]] = "fail"      # ❌ TypeError: unhashable type: 'list'
```

原因：dict 靠 hash 定位，如果 key 内容能变，hash 值也会变，就再也找不到了。

## 3. 函数默认参数：不要在默认值里放可变对象

```python
# ❌ 经典陷阱
def add_item(item, bucket=[]):
    bucket.append(item)
    return bucket

add_item(1)   # [1]
add_item(2)   # [1, 2]  ← 默认值在函数定义时只创建一次，被复用了！
```

```python
# ✅ 正确写法
def add_item(item, bucket=None):
    if bucket is None:
        bucket = []
    bucket.append(item)
    return bucket
```

## 4. 容器推导式

```python
# 列表推导式
squares = [x * x for x in range(10) if x % 2 == 0]

# 字典推导式
word_len = {w: len(w) for w in ["py", "java", "go"]}

# 集合推导式（自动去重）
uniq = {x % 3 for x in range(10)}

# 生成器表达式：不占内存，适合大数据
total = sum(x * x for x in range(1_000_000))
```

**什么时候别用推导式**：逻辑超过两层嵌套时，写成普通 `for` 循环更好读。

## 5. 参数打包与解包

```python
def func(*args, **kwargs):
    print(args)      # 位置参数 → 元组
    print(kwargs)    # 关键字参数 → 字典

func(1, 2, name="yh", age=20)
# (1, 2)
# {'name': 'yh', 'age': 20}
```

`*` 和 `**` 在调用时也能反向解包：

```python
nums = [1, 2, 3]
func(*nums)          # 等价于 func(1, 2, 3)

config = {"name": "yh"}
func(**config)       # 等价于 func(name="yh")
```

## 6. 切片

```python
s = "0123456789"
s[2:5]     # '234'   左闭右开
s[:3]      # '012'
s[7:]      # '789'
s[::-1]    # '9876543210'  反转
s[::2]     # '02468'  隔一个取一个
```

**注意**：切片会创建新对象。对很大的列表频繁切片要注意内存。

## 7. `is` 和 `==`

```python
a = [1, 2]
b = [1, 2]

a == b     # True   值相等
a is b     # False  不是同一个对象

x = None
if x is None:   # ✅ 判断 None 永远用 is
    ...
```

小整数（-5~256）和短字符串有**驻留机制**，`is` 可能碰巧返回 `True`，
但那是实现细节，不能依赖。

## 8. 真假值

以下都会被判定为 `False`：

```python
bool(0), bool(0.0), bool(""), bool([]), bool({}), bool(set()), bool(None)
```

所以判断容器是否为空，直接 `if not my_list:` 就好，不用 `len(my_list) == 0`。

---

## 我在这一章踩过的坑

1. `b = a` 以为是复制，改 `b` 把 `a` 也改了 → 学会用 `copy.deepcopy`
2. 默认参数用了 `[]`，两次调用结果串在一起 → 改成 `None` 哨兵
3. 用 `is` 比较字符串内容，本地跑对了，换台机器就错 → 值比较一律用 `==`

## 对应练习

- `python-basics/07-Python编码解码.py`
