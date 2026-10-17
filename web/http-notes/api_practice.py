"""HTTP 接口练习

【学习 HTTP 协议时写的练习脚本】
主要目的是亲手发一次请求，看清楚「请求长什么样、响应长什么样」。

运行：
    python web/http-notes/api_practice.py

依赖：requests（pip install requests）
"""
from __future__ import annotations

import json

import requests

BASE = "https://httpbin.org"  # httpbin 会把你的请求原样回显，非常适合学习


def section(title: str) -> None:
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def demo_get() -> None:
    section("1. GET 请求：参数放在 query string 里")
    resp = requests.get(
        f"{BASE}/get",
        params={"q": "python", "page": 1},
        timeout=10,
    )
    print("最终 URL：", resp.url)
    print("状态码：", resp.status_code)
    print("Content-Type：", resp.headers.get("Content-Type"))
    print("响应 JSON 中的 args：", json.dumps(resp.json()["args"], ensure_ascii=False))


def demo_post_json() -> None:
    section("2. POST 发送 JSON")
    resp = requests.post(
        f"{BASE}/post",
        json={"name": "yuhang", "skill": ["python", "flask"]},
        timeout=10,
    )
    data = resp.json()
    print("服务端收到的 Content-Type：", data["headers"]["Content-Type"])
    print("服务端收到的 body：", json.dumps(data["json"], ensure_ascii=False))


def demo_post_form() -> None:
    section("3. POST 提交表单（application/x-www-form-urlencoded）")
    resp = requests.post(
        f"{BASE}/post",
        data={"username": "admin", "password": "***"},
        timeout=10,
    )
    data = resp.json()
    print("Content-Type：", data["headers"]["Content-Type"])
    print("服务端解析出的 form：", data["form"])


def demo_headers() -> None:
    section("4. 自定义请求头")
    resp = requests.get(
        f"{BASE}/headers",
        headers={"X-Learning": "python-web-notes", "Accept": "application/json"},
        timeout=10,
    )
    for k, v in resp.json()["headers"].items():
        if k.lower().startswith("x-"):
            print(f"  {k}: {v}")


def demo_status_codes() -> None:
    section("5. 状态码：手动触发 404 / 500")
    for code in (404, 500):
        resp = requests.get(f"{BASE}/status/{code}", timeout=10)
        print(f"  请求 /status/{code} → 实际收到 {resp.status_code}")

    # raise_for_status：4xx/5xx 直接抛异常，比手写 if 简洁
    try:
        requests.get(f"{BASE}/status/404", timeout=10).raise_for_status()
    except requests.HTTPError as exc:
        print("  raise_for_status 捕获到：", exc)


def demo_timeout() -> None:
    section("6. 超时处理（必须设 timeout，否则可能永久卡住）")
    try:
        requests.get(f"{BASE}/delay/3", timeout=1)
    except requests.Timeout:
        print("  ✅ 1 秒超时如期触发 requests.Timeout")


def demo_session() -> None:
    section("7. Session 保持 Cookie")
    s = requests.Session()
    s.get(f"{BASE}/cookies/set/learning/python", timeout=10)
    resp = s.get(f"{BASE}/cookies", timeout=10)
    print("  Session 中保存的 Cookie：", resp.json()["cookies"])


def main() -> None:
    demos = [
        demo_get,
        demo_post_json,
        demo_post_form,
        demo_headers,
        demo_status_codes,
        demo_timeout,
        demo_session,
    ]
    for fn in demos:
        try:
            fn()
        except requests.RequestException as exc:
            print(f"⚠️  {fn.__name__} 失败（可能是网络问题）：{exc}")

    print("\n全部演示结束。\n")


if __name__ == "__main__":
    main()
