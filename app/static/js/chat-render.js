/* 渲染工具：Markdown 轻量解析、消息、卡片、toast */
window.Render = (function () {
  "use strict";

  const CHECK_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6L9 17l-5-5"/></svg>';
  const TRASH_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/></svg>';
  const AI_SVG = '<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="7" fill="#2563eb"/><path d="M9 21V11h4.4c2.2 0 3.6 1.2 3.6 3.2 0 2-1.4 3.2-3.6 3.2h-2V21H9zm2.4-5.6h1.9c.9 0 1.4-.4 1.4-1.2s-.5-1.2-1.4-1.2h-1.9v2.4z" fill="#fff"/><circle cx="21.5" cy="12.5" r="1.6" fill="#fff"/></svg>';
  const OK_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6L9 17l-5-5"/></svg>';

  function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  /* 轻量 Markdown：加粗、行内代码、无序列表、换行分段 */
  function parseMarkdown(text) {
    if (!text) return "";
    let lines = text.split(/\r?\n/);
    let html = "";
    let inList = false;

    function inline(s) {
      return esc(s)
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/`([^`]+)`/g, "<code>$1</code>");
    }

    for (let line of lines) {
      let trimmed = line.trim();
      if (/^[-*]\s+/.test(trimmed)) {
        if (!inList) { html += "<ul>"; inList = true; }
        html += "<li>" + inline(trimmed.replace(/^[-*]\s+/, "")) + "</li>";
      } else {
        if (inList) { html += "</ul>"; inList = false; }
        if (trimmed === "") { html += "<p></p>"; }
        else { html += "<p>" + inline(trimmed) + "</p>"; }
      }
    }
    if (inList) html += "</ul>";
    return html;
  }

  /* 任务卡片 */
  function taskCard(tasks) {
    if (!tasks || !tasks.length) {
      return '<div class="card"><div class="card-body" style="color:var(--muted)">当前还没有任何任务。</div></div>';
    }
    const done = tasks.filter(t => t.done);
    const todo = tasks.filter(t => !t.done);

    function group(name, items) {
      if (!items.length) return "";
      const rows = items.map((t, i) =>
        `<div class="row${t.done ? " is-done" : ""}">
          <span class="idx">${i + 1}</span>
          <span class="t">${esc(t.title)}</span>
        </div>`
      ).join("");
      return `<div class="card-body">
        <div class="group-title" style="padding-left:0">${name} <span>${items.length}</span></div>
        ${rows}
      </div>`;
    }

    return `<div class="card">
      <div class="card-head"><span>任务清单</span><span class="meta">${tasks.length} 项</span></div>
      ${group("待完成", todo)}
      ${group("已完成", done)}
      <div class="card-foot">${todo.length} 项待办 · ${done.length} 项已完成
        <span class="auto">数量由程序计算</span></div>
    </div>`;
  }

  /* 工作流步骤卡片 */
  function flowCard(steps, summary) {
    const items = (steps || []).map(s =>
      `<li class="step ok">
        <span class="bullet">${OK_SVG}</span>
        <span class="s-main">
          <span class="s-name"><code>${esc(s.name || s.action || "step")}</code></span>
          <span class="s-desc">${esc(s.desc || s.description || "")}</span>
        </span>
      </li>`
    ).join("");

    return `<div class="card">
      <div class="card-head"><span>执行计划</span><span class="meta">${(steps || []).length} 步</span></div>
      <div class="card-body">
        <ul class="flow-steps">${items}</ul>
        <div class="row" style="border-top:1px solid var(--line);margin-top:6px;padding-top:9px">
          <span class="t"><strong>${esc(summary || "")}</strong></span>
        </div>
      </div>
      <div class="card-foot">参数已校验<span class="auto">执行完成</span></div>
    </div>`;
  }

  /* 创建用户消息 */
  function userMessage(text) {
    const el = document.createElement("div");
    el.className = "msg user";
    el.innerHTML = `<div class="body"><div class="bubble">${esc(text)}</div></div>`;
    return el;
  }

  /* 创建 AI 消息 */
  function aiMessage(html) {
    const el = document.createElement("div");
    el.className = "msg ai";
    el.innerHTML = `<div class="avatar">${AI_SVG}</div><div class="body"><div class="text">${html}</div></div>`;
    return el;
  }

  /* 打字态 */
  function typingElement() {
    const el = document.createElement("div");
    el.className = "msg ai";
    el.id = "typing-indicator";
    el.innerHTML = `<div class="avatar">${AI_SVG}</div><div class="body"><div class="typing"><i></i><i></i><i></i></div></div>`;
    return el;
  }

  /* toast 提示 */
  let toastTimer;
  function toast(text) {
    let el = document.getElementById("toast");
    if (!el) return;
    el.textContent = text;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("show"), 1800);
  }

  return {
    esc, parseMarkdown, taskCard, flowCard,
    userMessage, aiMessage, typingElement, toast,
    CHECK_SVG, TRASH_SVG
  };
})();
