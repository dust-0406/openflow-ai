/*
 * OpenFlow AI · 前端主逻辑
 * ------------------------------------------------------------------
 * 接口（与 app/api/tasks.py、app/main.py 一一对应）：
 *   GET    /api/tasks           读取任务
 *   POST   /api/tasks           新建任务（body: {title}）
 *   PATCH  /api/tasks/{id}      切换完成状态（没有 /toggle 子路径）
 *   DELETE /api/tasks/{id}      删除任务
 *   POST   /api/agent/chat      对话（body: {message} → {reply, tasks?}）
 *   POST   /api/workflows/run   工作流（body: {message} → {plan, execution}）
 *
 * 渲染统一走 chat-render.js 暴露的 window.Render。
 */
(function () {
    "use strict";

    var R = window.Render;

    /* ================= DOM ================= */
    var thread = document.getElementById("thread");
    var composer = document.getElementById("composer");
    var input = document.getElementById("input");
    var sendBtn = document.getElementById("sendBtn");
    var modeHint = document.getElementById("modeHint");
    var toastEl = document.getElementById("toast");
    var toastText = document.getElementById("toastText");
    var toastAction = document.getElementById("toastAction");

    var sidebar = document.getElementById("sidebar");
    var todoList = document.getElementById("todoList");
    var doneList = document.getElementById("doneList");
    var totalCount = document.getElementById("totalCount");
    var todoCount = document.getElementById("todoCount");
    var doneCount = document.getElementById("doneCount");
    var sideStatus = document.getElementById("sideStatus");
    var quickAdd = document.getElementById("quickAdd");
    var newTaskInput = document.getElementById("newTaskInput");
    var addBtn = document.getElementById("addBtn");
    var taskSearch = document.getElementById("taskSearch");

    var tabChat = document.getElementById("tab-chat");
    var tabFlow = document.getElementById("tab-flow");
    var clearBtn = document.getElementById("clearBtn");
    var sideToggle = document.getElementById("sideToggle");
    var sideScrim = document.getElementById("sideScrim");
    var appEl = document.querySelector(".app");

    /* ================= 状态 ================= */
    var mode = "chat";      // chat | flow
    var busy = false;
    var currentTasks = [];  // 最近一次读到的任务，用于查重
    var searchQuery = "";   // 侧栏搜索关键词（小写）

    /* ================= 小工具 ================= */
    var toastTimer;
    var toastActionHandler = null;

    function toast(text, ms) {
        toastText.textContent = text;
        toastAction.hidden = true;
        toastActionHandler = null;
        toastEl.classList.add("show");
        clearTimeout(toastTimer);
        toastTimer = setTimeout(function () {
            toastEl.classList.remove("show");
        }, ms || 1800);
    }

    /* 带「撤销」的提示，停留时间给够 */
    function toastUndo(text, handler) {
        toast(text, 5200);
        toastAction.hidden = false;
        toastActionHandler = handler;
    }

    if (toastAction) {
        toastAction.addEventListener("click", function () {
            var handler = toastActionHandler;

            toastAction.hidden = true;
            toastActionHandler = null;
            toastEl.classList.remove("show");
            clearTimeout(toastTimer);

            if (handler) handler();
        });
    }

    function setSideStatus(text, isError) {
        if (!sideStatus) return;
        sideStatus.textContent = text;
        sideStatus.className = isError ? "err" : "";
    }

    function errorMessage(data, fallback) {
        if (!data) return fallback;
        var detail = data.detail;
        if (typeof detail === "string" && detail) return detail;
        if (detail && typeof detail === "object") {
            if (typeof detail.message === "string" && detail.message) return detail.message;
            return JSON.stringify(detail);
        }
        return fallback;
    }

    /* 统一请求：非 2xx 直接抛出可读错误，避免“点了没反应” */
    function request(url, options) {
        return fetch(url, options || {}).then(function (response) {
            return response.json().catch(function () { return null; }).then(function (data) {
                if (!response.ok) {
                    var error = new Error(errorMessage(data, "请求失败（HTTP " + response.status + "）"));
                    error.status = response.status;
                    error.data = data;
                    throw error;
                }
                return data;
            });
        });
    }

    function postJSON(url, body) {
        return request(url, {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify(body)
        });
    }

    /* ================= 侧栏 ================= */
    function taskRow(task) {
        return '<li class="task' + (task.done ? " done" : "") + '" data-id="' + task.id + '">' +
            '<button class="box" type="button" aria-label="切换完成状态">' + R.CHECK_SVG + '</button>' +
            '<span class="title">' + R.esc(task.title) + '</span>' +
            '<button class="del" type="button" aria-label="删除任务" title="删除">' + R.TRASH_SVG + '</button>' +
            '</li>';
    }

    function matchesSearch(task) {
        if (!searchQuery) return true;
        return String(task.title || "").toLowerCase().indexOf(searchQuery) !== -1;
    }

    function renderSidebar(tasks) {
        var visible = tasks.filter(matchesSearch);
        var todo = visible.filter(function (t) { return !t.done; });
        var done = visible.filter(function (t) { return t.done; });

        totalCount.textContent = visible.length;
        todoCount.textContent = todo.length;
        doneCount.textContent = done.length;

        todoList.innerHTML = todo.length
            ? todo.map(taskRow).join("")
            : '<li class="empty-side">' + (searchQuery ? "没有匹配的待办任务" : "没有待办任务") + '</li>';

        doneList.innerHTML = done.length
            ? done.map(taskRow).join("")
            : '<li class="empty-side">' + (searchQuery ? "没有匹配的已完成任务" : "还没有完成的任务") + '</li>';

        setSideStatus(searchQuery
            ? "筛选出 " + visible.length + " 个（共 " + tasks.length + " 个）"
            : "共 " + tasks.length + " 个任务");
    }

    function loadTasks() {
        return request("/api/tasks")
            .then(function (data) {
                var tasks = Array.isArray(data) ? data : (data && data.tasks) || [];
                currentTasks = tasks;
                renderSidebar(tasks);
                return tasks;
            })
            .catch(function (error) {
                setSideStatus("读取失败：" + error.message, true);
                throw error;
            });
    }

    function findTask(id) {
        for (var i = 0; i < currentTasks.length; i += 1) {
            if (currentTasks[i].id === id) return currentTasks[i];
        }
        return null;
    }

    function toggleTask(id, rowEl) {
        var task = findTask(id);

        if (!task) return;

        if (rowEl) rowEl.classList.add("is-busy");

        request("/api/tasks/" + id, {
            method: "PUT",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({done: !task.done})
        })
            .then(function (updated) {
                return loadTasks().then(function () {
                    toast(updated && updated.done ? "已标记完成" : "已恢复为待办");
                });
            })
            .catch(function (error) {
                if (rowEl) rowEl.classList.remove("is-busy");
                toast("操作失败：" + error.message);
            });
    }

    /* 删除先藏 5 秒，期间可撤销；不撤销才真的删 */
    function removeTask(id) {
        var index = -1;
        var task = null;
        var i;

        for (i = 0; i < currentTasks.length; i += 1) {
            if (currentTasks[i].id === id) {
                index = i;
                task = currentTasks[i];
                break;
            }
        }

        if (!task) return;

        currentTasks.splice(index, 1);
        renderSidebar(currentTasks);

        var undone = false;

        toastUndo("已删除「" + task.title + "」", function () {
            undone = true;
            currentTasks.splice(index, 0, task);
            renderSidebar(currentTasks);
            toast("已恢复");
        });

        setTimeout(function () {
            if (undone) return;

            request("/api/tasks/" + id, {method: "DELETE"})
                .then(function () { return loadTasks(); })
                .catch(function (error) {
                    toast("删除失败：" + error.message);
                    return loadTasks().catch(function () { return null; });
                });
        }, 5000);
    }

    /* 查重：忽略首尾空格、连续空格与大小写 */
    function normalizeTitle(text) {
        return String(text || "").trim().replace(/\s+/g, " ").toLowerCase();
    }

    function findDuplicate(title) {
        var key = normalizeTitle(title);
        if (!key) return null;

        for (var i = 0; i < currentTasks.length; i += 1) {
            if (normalizeTitle(currentTasks[i].title) === key) return currentTasks[i];
        }
        return null;
    }

    /* 把侧栏里那条同名任务滚到眼前并闪一下；侧栏收着就先展开 */
    function flashTask(id) {
        if (!isMobile() && appEl.classList.contains("is-collapsed")) setCollapsed(false, true);
        if (isMobile()) {
            sidebar.classList.add("open");
            sideScrim.classList.add("show");
        }

        var row = sidebar.querySelector('.task[data-id="' + id + '"]');
        if (!row) return;

        row.scrollIntoView({block: "nearest", behavior: "smooth"});
        row.classList.remove("is-flash");
        void row.offsetWidth;
        row.classList.add("is-flash");
        setTimeout(function () { row.classList.remove("is-flash"); }, 1600);
    }

    function createTask(title) {
        var dup = findDuplicate(title);

        if (dup) {
            toast("已创建过同名任务，请到左侧任务列表查看");
            flashTask(dup.id);
            return Promise.resolve(null);
        }

        return postJSON("/api/tasks", {title: title})
            .then(function (task) {
                return loadTasks().then(function () {
                    toast("已添加：" + title);
                    return task;
                });
            })
            .catch(function (error) {
                if (error.status === 409) {
                    var detail = (error.data && error.data.detail) || {};
                    toast("已创建过同名任务，请到左侧任务列表查看");

                    return loadTasks()
                        .then(function () {
                            if (detail.task_id) flashTask(detail.task_id);
                            return null;
                        })
                        .catch(function () { return null; });
                }

                toast("添加失败：" + error.message);
                return null;
            });
    }

    /* 事件委托：只在 .sidebar 上挂一次，列表重绘不会重复绑定 */
    sidebar.addEventListener("click", function (event) {
        var row = event.target.closest(".task");
        if (!row) return;

        var id = Number(row.getAttribute("data-id"));

        if (event.target.closest(".box")) {
            toggleTask(id, row);
        } else if (event.target.closest(".del")) {
            removeTask(id, row);
        }
    });

    /* ================= 对话区 ================= */
    function ensureThreadInner() {
        var inner = thread.querySelector(".thread-inner");
        if (inner && thread.querySelector(".empty")) {
            thread.innerHTML = "";
            inner = null;
        }
        if (!inner) {
            thread.innerHTML = "";
            inner = document.createElement("div");
            inner.className = "thread-inner";
            thread.appendChild(inner);
        }
        return inner;
    }

    function renderEmpty() {
        thread.innerHTML =
            '<div class="empty">' +
            '<h1>今天想完成什么？</h1>' +
            '<p>一句话描述需求，AI 会自动规划步骤并调用对应工具。可以试试下面的例子。</p>' +
            '<div class="chips">' +
            '<button class="chip" type="button" data-say="列出所有任务">列出所有任务<small>读取任务清单</small></button>' +
            '<button class="chip" type="button" data-action="create">创建新任务<small>输入名称后创建</small></button>' +
            '<button class="chip" type="button" data-say="统计完成情况" data-mode="flow">统计完成情况<small>规划步骤后执行</small></button>' +
            '</div></div>';
    }

    thread.addEventListener("click", function (event) {
        var chip = event.target.closest(".chip");
        if (!chip) return;

        // 创建任务不走模型：直接弹输入框，名称由用户填
        if (chip.getAttribute("data-action") === "create") {
            openCreateForm();
            return;
        }

        var wanted = chip.getAttribute("data-mode");
        if (wanted && wanted !== mode) setMode(wanted);

        // 气泡里显示的就是按钮文案，避免“点 A 发 B”
        send(chip.getAttribute("data-say") || chip.textContent.trim());
    });

    function scrollDown() {
        requestAnimationFrame(function () {
            thread.scrollTop = thread.scrollHeight;
        });
    }

    function addUserMsg(text) {
        var inner = ensureThreadInner();
        inner.appendChild(R.userMessage(text));
        scrollDown();
    }

    function addAIMsg(html) {
        var inner = ensureThreadInner();
        inner.appendChild(R.aiMessage(html));
        scrollDown();
        return inner;
    }

    function addTyping() {
        var inner = ensureThreadInner();
        inner.appendChild(R.typingElement());
        scrollDown();
    }

    function removeTyping() {
        var node = document.getElementById("typing-indicator");
        if (node) node.remove();
    }

    /* ================= 新建任务输入框 ================= */
    function openCreateForm() {
        var existing = document.getElementById("create-form");
        if (existing) {
            existing.querySelector(".create-input").focus();
            return;
        }

        var inner = ensureThreadInner();

        var row = document.createElement("div");
        row.className = "msg ai";
        row.id = "create-form";
        row.innerHTML =
            '<div class="body">' +
            '<div class="card create-card">' +
            '<div class="card-head">' +
            '<span class="create-title"><span class="dotmark"></span>新建任务</span>' +
            '<button type="button" class="card-x" data-act="cancel" aria-label="关闭">×</button>' +
            '</div>' +
            '<div class="card-body">' +
            '<div class="create-field">' +
            '<input class="create-input" type="text" maxlength="200" ' +
            'placeholder="输入任务名称，例如「复习 FastAPI 中间件」">' +
            '<span class="create-count">0 / 200</span>' +
            '</div>' +
            '<p class="create-tip">创建后会立即出现在左侧任务列表，可随时勾选完成。</p>' +
            '</div>' +
            '<div class="card-foot create-actions">' +
            '<button type="button" class="btn btn-primary" data-act="submit" disabled>创建任务</button>' +
            '<button type="button" class="btn btn-ghost" data-act="cancel">取消</button>' +
            '<span class="create-hint">Enter 创建 · Esc 取消</span>' +
            '</div></div></div>';

        inner.appendChild(row);
        scrollDown();

        var field = row.querySelector(".create-input");
        var counter = row.querySelector(".create-count");
        var submitBtn = row.querySelector('[data-act="submit"]');
        var tip = row.querySelector(".create-tip");
        var tipDefault = tip.textContent;

        field.focus();

        function showTip(text, isError) {
            tip.textContent = text;
            tip.classList.toggle("is-error", !!isError);
        }

        function syncField() {
            counter.textContent = field.value.length + " / 200";
            submitBtn.disabled = field.value.trim().length === 0;
            if (tip.classList.contains("is-error")) showTip(tipDefault, false);
        }

        function close() {
            row.remove();
            input.focus();
        }

        function commit() {
            var title = field.value.trim();

            if (!title) {
                toast("先输入任务名称");
                field.focus();
                return;
            }

            var dup = findDuplicate(title);
            if (dup) {
                showTip("已创建过同名任务，可直接在左侧列表查看。", true);
                flashTask(dup.id);
                return;
            }

            submitBtn.disabled = true;
            submitBtn.textContent = "创建中…";

            createTask(title).then(function (task) {
                if (!task) {
                    submitBtn.disabled = false;
                    submitBtn.textContent = "创建任务";
                    field.focus();
                    return;
                }

                row.remove();
                showCreatedTask(task);
                input.focus();
            });
        }

        field.addEventListener("input", syncField);

        field.addEventListener("keydown", function (event) {
            if (event.key === "Enter" && !event.isComposing) {
                event.preventDefault();
                commit();
            } else if (event.key === "Escape") {
                event.preventDefault();
                close();
            }
        });

        row.addEventListener("click", function (event) {
            var btn = event.target.closest("[data-act]");
            if (!btn) return;

            if (btn.getAttribute("data-act") === "submit") commit();
            else close();
        });
    }

    /* 创建成功后的结果卡片：编号、状态、时间、后续动作 */
    function showCreatedTask(task) {
        var now = new Date();
        var time = String(now.getHours()).padStart(2, "0") + ":" +
                   String(now.getMinutes()).padStart(2, "0");

        var html =
            '<div class="card done-card">' +
            '<div class="card-head">' +
            '<span class="done-title"><span class="done-badge">' + R.CHECK_SVG + '</span>任务已创建</span>' +
            '<span class="meta">#' + task.id + '</span>' +
            '</div>' +
            '<div class="card-body">' +
            '<div class="done-name">' + R.esc(task.title) + '</div>' +
            '<div class="done-meta">待完成 · 已加入左侧列表 · ' + time + '</div>' +
            '</div>' +
            '<div class="card-foot done-actions">' +
            '<button type="button" class="btn btn-primary" data-act="again">再建一个</button>' +
            '<button type="button" class="btn btn-ghost" data-act="list">查看全部任务</button>' +
            '</div></div>';

        var inner = ensureThreadInner();
        var node = R.aiMessage(html);
        inner.appendChild(node);
        scrollDown();

        node.addEventListener("click", function (event) {
            var btn = event.target.closest("[data-act]");
            if (!btn) return;

            if (btn.getAttribute("data-act") === "again") openCreateForm();
            else send("列出所有任务");
        });
    }

    /* ================= 工作流结果 ================= */
    function stepDescription(step) {
        var args = (step && step.arguments) || {};

        switch (step && step.action) {
            case "list_tasks":
                return "读取全部任务";
            case "create_task":
                return "新建任务：" + (args.title || "");
            case "count_tasks":
                return "按完成状态统计上一步返回的任务";
            case "count_incomplete_tasks":
                return "统计完成与未完成数量";
            default:
                return "执行自定义步骤";
        }
    }

    function workflowSummary(execution) {
        var results = (execution && execution.results) || [];

        for (var i = results.length - 1; i >= 0; i -= 1) {
            var output = results[i] && results[i].output;

            if (output && typeof output.total_tasks === "number") {
                return "共 " + output.total_tasks + " 项：待完成 " +
                    output.incomplete_tasks + " 项，已完成 " +
                    output.completed_tasks + " 项。";
            }
        }

        if (execution && execution.status === "success") {
            return "工作流执行完毕，共完成 " + (execution.completed_steps || 0) + " 个步骤。";
        }

        return "工作流未成功完成。";
    }

    /* ================= 发送 ================= */
    function send(text) {
        if (busy) return;

        text = (text || "").trim();
        if (!text) return;

        busy = true;
        syncSendState();

        addUserMsg(text);
        addTyping();

        var task;

        if (mode === "flow") {
            task = postJSON("/api/workflows/run", {message: text}).then(function (data) {
                removeTyping();

                var plan = (data && data.plan) || {};
                var execution = (data && data.execution) || {};
                var steps = (plan.steps || []).map(function (step) {
                    return {name: step.action, desc: stepDescription(step)};
                });

                var html = "计划已生成并执行完毕。" +
                    R.flowCard(steps, workflowSummary(execution));

                addAIMsg(html);
            });
        } else {
            task = postJSON("/api/agent/chat", {message: text}).then(function (data) {
                removeTyping();

                var reply = (data && data.reply) || "";
                var tasks = (data && data.tasks) || null;

                var html = R.parseMarkdown(reply || (tasks ? "" : "AI 没有返回文本回复。"));
                if (tasks && tasks.length) html += R.taskCard(tasks);

                addAIMsg(html);
            });
        }

        task
            .then(function () {
                return loadTasks().catch(function () { /* 侧栏刷新失败不打断对话 */ });
            })
            .catch(function (error) {
                removeTyping();
                var inner = addAIMsg('');
                var textEl = inner.lastElementChild.querySelector(".text");
                if (textEl) {
                    textEl.classList.add("is-error");
                    textEl.innerHTML = R.parseMarkdown("**请求失败**：" + error.message);
                }
            })
            .then(function () {
                busy = false;
                syncSendState();
                scrollDown();
                input.focus();
            });
    }

    function syncSendState() {
        sendBtn.disabled = busy || input.value.trim().length === 0;
    }

    /* ================= 输入框 ================= */
    function autoGrow() {
        input.style.height = "auto";
        input.style.height = Math.min(input.scrollHeight || 24, 168) + "px";
    }

    input.addEventListener("input", function () {
        autoGrow();
        syncSendState();
    });

    input.addEventListener("keydown", function (event) {
        if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
            event.preventDefault();
            composer.requestSubmit();
        }
    });

    composer.addEventListener("submit", function (event) {
        event.preventDefault();

        var value = input.value;
        input.value = "";
        autoGrow();
        syncSendState();
        send(value);
    });

    /* ================= 模式切换 ================= */
    function setMode(next) {
        mode = next === "flow" ? "flow" : "chat";

        var isChat = mode === "chat";
        tabChat.setAttribute("aria-selected", String(isChat));
        tabFlow.setAttribute("aria-selected", String(!isChat));

        modeHint.innerHTML = '<span class="pip"></span>' + (isChat ? "对话模式" : "工作流模式");
        input.placeholder = isChat
            ? "告诉我你想做什么，我来帮你执行"
            : "描述要执行的工作流，例如「统计已完成和未完成的数量」";

        input.focus();
    }

    tabChat.addEventListener("click", function () { setMode("chat"); });
    tabFlow.addEventListener("click", function () { setMode("flow"); });

    /* 输入框里的模式标签也可以点：点一下切到另一种模式 */
    if (modeHint) {
        modeHint.addEventListener("click", function () {
            setMode(mode === "chat" ? "flow" : "chat");
        });
    }

    /* ================= 其它 ================= */
    clearBtn.addEventListener("click", function () {
        renderEmpty();
        toast("对话已清空");
    });

    addBtn.addEventListener("click", function () {
        quickAdd.hidden = !quickAdd.hidden;
        if (!quickAdd.hidden) newTaskInput.focus();
    });

    taskSearch.addEventListener("input", function () {
        searchQuery = taskSearch.value.trim().toLowerCase();
        renderSidebar(currentTasks);
    });

    taskSearch.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
            taskSearch.value = "";
            searchQuery = "";
            renderSidebar(currentTasks);
            taskSearch.blur();
        }
    });

    newTaskInput.addEventListener("input", function () {
        quickAdd.classList.remove("is-error");
    });

    newTaskInput.addEventListener("keydown", function (event) {
        if (event.key !== "Enter" || event.isComposing) return;

        event.preventDefault();

        var title = newTaskInput.value.trim();
        if (!title) return;

        var dup = findDuplicate(title);
        if (dup) {
            quickAdd.classList.add("is-error");
            newTaskInput.select();
            toast("已创建过同名任务，请到左侧任务列表查看");
            flashTask(dup.id);
            return;
        }

        quickAdd.classList.remove("is-error");

        createTask(title).then(function (task) {
            if (!task) return;
            newTaskInput.value = "";
            quickAdd.hidden = true;
        });
    });

    /* ================= 侧栏折叠 / 移动端抽屉 ================= */    var SIDE_KEY = "openflow.sidebar";
    var mobileQuery = window.matchMedia("(max-width: 860px)");

    function isMobile() {
        return mobileQuery.matches;
    }

    function setCollapsed(collapsed, remember) {
        appEl.classList.toggle("is-collapsed", !!collapsed && !isMobile());
        sideToggle.setAttribute("aria-expanded", String(!collapsed));
        sideToggle.setAttribute("aria-label", collapsed ? "展开任务面板" : "收起任务面板");
        sideToggle.setAttribute("title", collapsed ? "展开任务面板" : "收起任务面板");

        if (remember) {
            try {
                localStorage.setItem(SIDE_KEY, collapsed ? "collapsed" : "open");
            } catch (e) { /* 隐私模式下忽略 */ }
        }
    }

    function closeDrawer() {
        sidebar.classList.remove("open");
        sideScrim.classList.remove("show");
    }

    function toggleSidebar() {
        if (isMobile()) {
            var willOpen = !sidebar.classList.contains("open");
            sidebar.classList.toggle("open", willOpen);
            sideScrim.classList.toggle("show", willOpen);
            sideToggle.setAttribute("aria-expanded", String(willOpen));
            return;
        }

        setCollapsed(!appEl.classList.contains("is-collapsed"), true);
    }

    function applySavedSidebar() {
        var saved = null;
        try { saved = localStorage.getItem(SIDE_KEY); } catch (e) { /* ignore */ }

        if (isMobile()) {
            appEl.classList.remove("is-collapsed");
            closeDrawer();
        } else {
            setCollapsed(saved === "collapsed", false);
        }
    }

    sideToggle.addEventListener("click", toggleSidebar);
    sideScrim.addEventListener("click", closeDrawer);

    /* 移动端点了任务就把抽屉收回去 */
    sidebar.addEventListener("click", function (event) {
        if (isMobile() && event.target.closest(".task")) closeDrawer();
    });

    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") closeDrawer();
    });

    applySavedSidebar();
    if (mobileQuery.addEventListener) mobileQuery.addEventListener("change", applySavedSidebar);
    else if (mobileQuery.addListener) mobileQuery.addListener(applySavedSidebar);

    /* ================= 启动 ================= */
    renderEmpty();
    loadTasks().catch(function () { /* 错误已写入侧栏底部的 #sideStatus */ });
    autoGrow();
    syncSendState();
    input.focus();
})();
