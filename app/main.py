from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from app import database
from app.services import ai_service
from fastapi.responses import HTMLResponse
app = FastAPI(
    title="OpenFlow AI",
    description="An open-source AI automation platform",
    version="0.1.0",
)


class TaskInput(BaseModel):
    title: str


@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!DOCTYPE html>
    <html lang="zh-CN">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>OpenFlow AI</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                max-width: 700px;
                margin: 60px auto;
                padding: 20px;
                background: #f4f6f8;
                color: #222;
            }
            .card {
                background: white;
                padding: 24px;
                border-radius: 12px;
                box-shadow: 0 4px 16px #0001;
            }
            input, button {
                padding: 10px;
                font-size: 15px;
            }
            input { width: 65%; }
            button {
                cursor: pointer;
                background: #2563eb;
                color: white;
                border: 0;
                border-radius: 5px;
            }
            li { margin: 12px 0; }
            .done { text-decoration: line-through; color: gray; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>OpenFlow AI 🚀</h1>
            <p>你的开源 AI 自动化平台，从这里开始。</p>
            <h2>任务管理器</h2>
            <form id="task-form">
                <input id="task-input" placeholder="输入一个任务..." required>
                <button type="submit">添加</button>
            </form>
            <ul id="tasks"></ul>
            <p id="status"></p>

            <hr style="margin: 28px 0; border: 0; border-top: 1px solid #e5e7eb;">
            <h2>DeepSeek AI 助手</h2>
            <p>试试输入“查看我的任务”或“创建一个学习 Python 的任务”。</p>
            <div id="chat-messages" aria-live="polite" style="background:#f8fafc; border-radius:8px; padding:12px; min-height:80px; white-space:pre-wrap;"></div>
            <form id="chat-form" style="margin-top:12px;">
                <textarea id="chat-input" rows="3" maxlength="2000" placeholder="输入你想让 AI 助手做什么……" required style="box-sizing:border-box; width:100%; padding:10px; font:inherit; border:1px solid #cbd5e1; border-radius:6px;"></textarea>
                <button id="chat-send" type="submit" style="margin-top:8px;">发送给 AI</button>
            </form>
            <p id="chat-status" role="status"></p>
        </div>
        <script>
            const form = document.getElementById("task-form");
            const input = document.getElementById("task-input");
            const list = document.getElementById("tasks");
            const status = document.getElementById("status");
            const chatForm = document.getElementById("chat-form");
            const chatInput = document.getElementById("chat-input");
            const chatMessages = document.getElementById("chat-messages");
            const chatStatus = document.getElementById("chat-status");
            const chatSend = document.getElementById("chat-send");

            function addChatMessage(role, text) {
                const line = document.createElement("p");
                line.style.margin = "8px 0";
                const prefix = document.createElement("strong");
                prefix.textContent = role + "：";
                const content = document.createElement("span");
                content.textContent = text;
                line.append(prefix, content);
                chatMessages.appendChild(line);
                chatMessages.scrollTop = chatMessages.scrollHeight;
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
                    addChatMessage("OpenFlow AI", data.reply || "AI 没有返回文本回复。");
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
        </script>
    </body>
    </html>
    """


class SummaryRequest(BaseModel):
    text: str


@app.post("/api/ai/summarize")
def summarize(request: SummaryRequest):

    result = ai_service.summarize_text(
        request.text
    )

    return result

class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


@app.post("/api/agent/chat")
def agent_chat(request: AgentChatRequest):
    message = request.message.strip()
    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty.",
        )

    try:
        # Import lazily so the rest of the app can still start if the
        # DeepSeek API configuration needs to be fixed.
        from app.agent import run_agent
        reply = run_agent(message)
        return {"reply": reply}
    except Exception:
        # Avoid exposing API keys, provider details, or internal traces.
        raise HTTPException(
            status_code=502,
            detail="DeepSeek Agent 请求失败，请检查 API 配置并查看终端日志。",
        )


@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "project": "OpenFlow AI",
        "database": "sqlite",
    }


@app.get("/api/tasks")
def get_tasks():
    return database.get_all_tasks()


@app.post("/api/tasks", status_code=201)
def create_task(task: TaskInput):
    title = task.title.strip()

    if not title:
        raise HTTPException(
            status_code=400,
            detail="Task title cannot be empty",
        )

    return database.add_task(title)


@app.patch("/api/tasks/{task_id}")
def update_task(task_id: int):
    task = database.toggle_task(task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    return task


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int):
    task = database.remove_task(task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    return task


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

