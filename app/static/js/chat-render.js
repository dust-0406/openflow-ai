/*
 * OpenFlow AI · 聊天渲染器
 * ------------------------------------------------------------------
 * 作用：
 *   1. 把模型返回的 Markdown（**加粗** / `代码` / - 列表）安全地渲染成 HTML
 *   2. 把任务列表渲染成卡片，数量与分组由前端根据数据计算，不依赖模型
 *
 * 依赖：无（不引任何 CDN，纯原生 JS）
 * 安全：所有文本先 escapeHtml 再拼接，模型输出不可能注入脚本
 *
 * 放置位置：app/static/js/chat-render.js
 * 引入方式：在 index.html 的 app.js 之前加
 *          <script src="/static/js/chat-render.js" defer></script>
 */
(function () {
    "use strict";

    /* ---------------- 基础转义 ---------------- */
    function escapeHtml(text) {
        return String(text)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;");
    }

    /* ---------------- 行内标记：加粗、行内代码 ---------------- */
    function renderInline(text) {
        return escapeHtml(text)
            .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
            .replace(/`(.+?)`/g, "<code>$1</code>");
    }

    /* ---------------- 极简 Markdown ---------------- */
    function renderMarkdown(text) {
        var lines = String(text).split(/\r?\n/);
        var html = "";
        var list = [];

        function flushList() {
            if (!list.length) return;
            html += "<ul>" + list.map(function (item) {
                return "<li>" + renderInline(item) + "</li>";
            }).join("") + "</ul>";
            list = [];
        }

        lines.forEach(function (raw) {
            var line = raw.trim();
            if (!line) { flushList(); return; }

            var bullet = line.match(/^[-*]\s+(.*)$/);
            if (bullet) { list.push(bullet[1]); return; }

            flushList();

            var heading = line.match(/^#{1,6}\s+(.*)$/);
            if (heading) {
                html += "<p><strong>" + renderInline(heading[1]) + "</strong></p>";
                return;
            }

            html += "<p>" + renderInline(line) + "</p>";
        });

        flushList();
        return html;
    }

    /* ---------------- 任务卡片 ---------------- */
    function renderTaskCard(tasks) {
        tasks = Array.isArray(tasks) ? tasks : [];

        var done = tasks.filter(function (t) { return t.done; });
        var todo = tasks.filter(function (t) { return !t.done; });

        if (!tasks.length) {
            return '<div class="of-task-card">'
                 + '<div class="of-empty">当前还没有任何任务。</div>'
                 + '</div>';
        }

        function group(title, items) {
            if (!items.length) return "";
            var rows = items.map(function (task, index) {
                return '<li class="' + (task.done ? "is-done" : "") + '">'
                     + '<span class="of-idx">' + (index + 1) + '</span>'
                     + '<span class="of-title">' + escapeHtml(task.title) + '</span>'
                     + '</li>';
            }).join("");

            return '<div class="of-task-group">'
                 + '<div class="of-task-group-title">' + title
                 + '<span class="of-count">' + items.length + '</span></div>'
                 + '<ul class="of-task-list">' + rows + '</ul>'
                 + '</div>';
        }

        return '<div class="of-task-card">'
             + '<div class="of-task-head"><span>任务清单</span>'
             + '<span class="of-pill">共 ' + tasks.length + ' 项</span></div>'
             + group("待完成", todo)
             + group("已完成", done)
             + '<div class="of-task-foot">'
             + '<b>' + todo.length + '</b> 项待办 · <b>' + done.length + '</b> 项已完成'
             + '</div>'
             + '</div>';
    }

    /* ---------------- 追加一条消息 ---------------- */
    /*
     * @param container 消息容器元素
     * @param role      "user" 或 "ai"
     * @param payload   { text?: string, tasks?: Array }
     */
    function appendMessage(container, role, payload) {
        payload = payload || {};

        var row = document.createElement("div");
        row.className = "of-msg " + (role === "user" ? "user" : "ai");

        var avatar = document.createElement("div");
        avatar.className = "of-avatar";
        avatar.textContent = role === "user" ? "你" : "AI";

        var bubble = document.createElement("div");
        bubble.className = "of-bubble" + (payload.tasks ? " has-card" : "");

        var html = "";
        if (payload.text) html += renderMarkdown(payload.text);
        if (payload.tasks) html += renderTaskCard(payload.tasks);

        bubble.innerHTML = html;
        row.append(avatar, bubble);
        container.appendChild(row);
        container.scrollTop = container.scrollHeight;
    }

    window.ChatRender = {
        escapeHtml: escapeHtml,
        renderMarkdown: renderMarkdown,
        renderTaskCard: renderTaskCard,
        appendMessage: appendMessage
    };
})();
