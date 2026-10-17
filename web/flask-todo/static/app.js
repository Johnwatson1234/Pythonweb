/**
 * 待办清单前端逻辑 —— 原生 JS，没有用任何框架
 *
 * 这一段代码让我真正理解了「前后端分离」：
 * 后端只提供 JSON 接口，页面长什么样完全由前端决定。
 *
 * 涉及的知识点：
 *   1. fetch 调用 REST API
 *   2. 必须设置 Content-Type: application/json，否则后端 get_json() 拿不到数据
 *   3. 用 HTTP 状态码判断成功与否，而不是靠字符串匹配
 *   4. 事件委托：给列表绑定一个监听器，处理所有按钮点击
 *   5. XSS 防护：用 textContent 而不是 innerHTML 插入用户内容
 */

const API = "/api/todos";

const listEl = document.getElementById("todo-list");
const emptyEl = document.getElementById("empty");
const statsEl = document.getElementById("stats");
const formEl = document.getElementById("composer");
const inputEl = document.getElementById("title-input");
const filtersEl = document.getElementById("filters");

let todos = [];
let filter = "all"; // all | pending | done

/* ------------------------------------------------------------
 * 工具
 * ------------------------------------------------------------ */
async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  // 204 没有响应体
  if (res.status === 204) return null;

  const data = await res.json().catch(() => ({}));

  if (!res.ok) {
    throw new Error(data.error || `请求失败（HTTP ${res.status}）`);
  }
  return data;
}

function toast(message) {
  let el = document.querySelector(".toast");
  if (!el) {
    el = document.createElement("div");
    el.className = "toast";
    document.body.appendChild(el);
  }
  el.textContent = message;
  el.classList.add("is-visible");
  clearTimeout(el._timer);
  el._timer = setTimeout(() => el.classList.remove("is-visible"), 2000);
}

/* ------------------------------------------------------------
 * 渲染
 * ------------------------------------------------------------ */
function visibleTodos() {
  if (filter === "pending") return todos.filter((t) => !t.done);
  if (filter === "done") return todos.filter((t) => t.done);
  return todos;
}

function render() {
  const items = visibleTodos();
  listEl.innerHTML = "";

  emptyEl.hidden = items.length > 0;

  for (const todo of items) {
    const li = document.createElement("li");
    li.className = "todo-item" + (todo.done ? " todo-item--done" : "");
    li.dataset.id = todo.id;

    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.className = "todo-item__check";
    checkbox.checked = todo.done;

    // ✅ 用 textContent 而不是 innerHTML —— 防止用户输入 <script> 造成 XSS
    const title = document.createElement("span");
    title.className = "todo-item__title";
    title.textContent = todo.title;

    const time = document.createElement("span");
    time.className = "todo-item__time";
    time.textContent = todo.created_at.slice(5, 16).replace("T", " ");

    const del = document.createElement("button");
    del.className = "todo-item__del";
    del.textContent = "删除";

    li.append(checkbox, title, time, del);
    listEl.appendChild(li);
  }

  const done = todos.filter((t) => t.done).length;
  statsEl.textContent = `共 ${todos.length} 条 · 已完成 ${done} 条 · 未完成 ${todos.length - done} 条`;
}

/* ------------------------------------------------------------
 * 数据操作
 * ------------------------------------------------------------ */
async function load() {
  try {
    todos = await api(API);
    render();
  } catch (err) {
    toast(err.message);
  }
}

async function addTodo(title) {
  const created = await api(API, {
    method: "POST",
    body: JSON.stringify({ title }),
  });
  todos.unshift(created);
  render();
}

async function toggleTodo(id, done) {
  const updated = await api(`${API}/${id}`, {
    method: "PUT",
    body: JSON.stringify({ done }),
  });
  const idx = todos.findIndex((t) => t.id === id);
  if (idx !== -1) todos[idx] = updated;
  render();
}

async function removeTodo(id) {
  await api(`${API}/${id}`, { method: "DELETE" });
  todos = todos.filter((t) => t.id !== id);
  render();
}

/* ------------------------------------------------------------
 * 事件绑定
 * ------------------------------------------------------------ */
formEl.addEventListener("submit", async (e) => {
  e.preventDefault();
  const title = inputEl.value.trim();
  if (!title) return;

  try {
    await addTodo(title);
    inputEl.value = "";
  } catch (err) {
    toast(err.message);
  }
});

// 事件委托：只绑定一次，动态添加的元素也能响应
listEl.addEventListener("click", async (e) => {
  const li = e.target.closest(".todo-item");
  if (!li) return;
  const id = Number(li.dataset.id);

  try {
    if (e.target.classList.contains("todo-item__del")) {
      await removeTodo(id);
    } else if (
      e.target.classList.contains("todo-item__check") ||
      e.target.classList.contains("todo-item__title")
    ) {
      const todo = todos.find((t) => t.id === id);
      await toggleTodo(id, !todo.done);
    }
  } catch (err) {
    toast(err.message);
  }
});

filtersEl.addEventListener("click", (e) => {
  if (!e.target.dataset.filter) return;
  filter = e.target.dataset.filter;
  filtersEl
    .querySelectorAll(".filters__btn")
    .forEach((b) => b.classList.toggle("is-active", b === e.target));
  render();
});

/* ------------------------------------------------------------
 * 启动
 * ------------------------------------------------------------ */
load();
