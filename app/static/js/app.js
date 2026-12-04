  const form = document.getElementById("task-form");
            const input = document.getElementById("task-input");
            const list = document.getElementById("tasks");
            const status = document.getElementById("status");
            const chatForm = document.getElementById("chat-form");
            const chatInput = document.getElementById("chat-input");
            const chatMessages = document.getElementById("chat-messages");
            const chatStatus = document.getElementById("chat-status");
            const chatSend = document.getElementById("chat-send");
            const workflowForm = document.getElementById("workflow-form");
            const workflowInput = document.getElementById("workflow-input");
            const workflowRun = document.getElementById("workflow-run");
            const workflowStatus = document.getElementById("workflow-status");
            const workflowResult = document.getElementById("workflow-result");

            workflowForm.addEventListener("submit", async event => {
                event.preventDefault();

                const message = workflowInput.value.trim();
                if (!message) return;

                workflowRun.disabled = true;
                workflowStatus.textContent = "DeepSeek 正在规划并执行工作流……";
                workflowResult.textContent = "";

                try {
                    const response = await fetch("/api/workflows/run", {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify({ message })
                    });

                    const data = await response.json();

                    if (!response.ok) {
                        const detail = typeof data.detail === "string"
                            ? data.detail
                            : JSON.stringify(data.detail);

                        throw new Error(detail || "工作流请求失败");
                    }

                    workflowResult.textContent = JSON.stringify(data, null, 2);

                    if (data.execution && data.execution.status === "success") {
                        workflowStatus.textContent =
                            `工作流执行成功，共完成 ${data.execution.completed_steps} 个步骤。`;
                    } else {
                        workflowStatus.textContent = "工作流未能成功完成。";
                    }

                    await loadTasks();
                } catch (error) {
                    workflowStatus.textContent = "执行失败：" + error.message;
                } finally {
                    workflowRun.disabled = false;
                }
            });
            function addChatMessage(role, payload) {
                const isUser = role === "你";

                ChatRender.appendMessage(
                    chatMessages,
                    isUser ? "user" : "ai",
                    typeof payload === "string" ? {text: payload} : payload
                );
            }

            async function loadTasks() {
                const response = await fetch("/api/tasks");
                const tasks = await response.json();
                list.replaceChildren();

                tasks.forEach(task => {
                    const li = document.createElement("li");
                    const label = document.createElement("span");
                    label.textContent = task.title;
                    if (task.done) label.className = "done";

                    const toggle = document.createElement("button");
                    toggle.textContent = task.done ? "撤销" : "完成";
                    toggle.style.marginLeft = "10px";
                    toggle.onclick = async () => {
                        await fetch(`/api/tasks/${task.id}`, {
                            method: "PATCH"
                        });
                        loadTasks();
                    };

                    const remove = document.createElement("button");
                    remove.textContent = "删除";
                    remove.style.marginLeft = "6px";
                    remove.onclick = async () => {
                        await fetch(`/api/tasks/${task.id}`, {
                            method: "DELETE"
                        });
                        loadTasks();
                    };

                    li.append(label, toggle, remove);
                    list.appendChild(li);
                });

                status.textContent = `共 ${tasks.length} 个任务`;
            }

            form.addEventListener("submit", async event => {
                event.preventDefault();
                const title = input.value.trim();
                if (!title) return;

                const response = await fetch("/api/tasks", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({title})
                });

                if (response.ok) {
                    input.value = "";
                    loadTasks();
                } else {
                    status.textContent = "添加失败，请重试。";
                }
            });

            chatForm.addEventListener("submit", async event => {
                event.preventDefault();
                const message = chatInput.value.trim();
                if (!message) return;

                addChatMessage("你", message);
                chatInput.value = "";
                chatSend.disabled = true;
                chatStatus.textContent = "DeepSeek 正在处理……";

                try {
                    const response = await fetch("/api/agent/chat", {
                        method: "POST",
                        headers: {"Content-Type": "application/json"},
                        body: JSON.stringify({message})
                    });
                    const data = await response.json();
                    if (!response.ok) {
                        throw new Error(data.detail || "请求失败，请稍后重试。");
                    }
                    addChatMessage("OpenFlow AI", {
                        text: data.reply || (data.tasks ? "" : "AI 没有返回文本回复。"),
                        tasks: data.tasks || null
                    });
                    chatStatus.textContent = "完成";
                    await loadTasks();
                } catch (error) {
                    chatStatus.textContent = "请求失败：" + error.message;
                } finally {
                    chatSend.disabled = false;
                    chatInput.focus();
                }
            });

            loadTasks();