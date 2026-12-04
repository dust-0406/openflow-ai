# OpenFlow AI

**An AI-powered workflow automation platform built with FastAPI.**

**一个基于 FastAPI 构建的 AI 工作流自动化平台。**

OpenFlow AI integrates AI agents, tool calling, workflow execution, and task management into one application. It provides a practical example of building an AI-powered backend application with Python.

OpenFlow AI 将 AI Agent、工具调用、工作流执行和任务管理整合到一个应用中，展示了如何使用 Python 构建 AI 驱动的后端应用。

---

## Features | 核心功能

- **AI Agent** — Interacts with users and invokes application tools to perform tasks.
- **AI 智能体** — 与用户交互，并调用应用工具执行任务。

- **Tool Calling** — Supports task-related tools, including listing and creating tasks.
- **工具调用** — 支持任务查询、任务创建等工具。

- **Workflow Engine** — Executes multi-step workflows and passes results between steps.
- **工作流引擎** — 支持多步骤工作流执行，以及步骤之间的数据传递。

- **Task Management** — Provides task creation, listing, updating, and deletion.
- **任务管理** — 支持任务创建、查询、更新和删除。

- **AI Text Summarization** — Uses an AI model to summarize text.
- **AI 文本摘要** — 使用 AI 模型对文本进行总结。

- **Web Interface** — Provides a browser-based interface for task management and AI interaction.
- **网页界面** — 提供任务管理和 AI 交互页面。

---

## Tech Stack | 技术栈

| Technology | Purpose |
|---|---|
| Python | Backend development |
| FastAPI | API framework |
| SQLite | Database |
| DeepSeek API | AI model integration |
| OpenAI Python SDK | AI API client |
| HTTPX | HTTP client |
| Jinja2 | HTML templating |
| HTML / CSS / JavaScript | Frontend |
| Pytest | Automated testing |

---

## Project Structure | 项目结构

```text
openflow-ai/
├── app/
│   ├── api/
│   │   └── tasks.py
│   ├── services/
│   │   ├── ai_service.py
│   │   └── summarizer.py
│   ├── static/
│   │   ├── css/
│   │   └── js/
│   ├── templates/
│   │   └── index.html
│   ├── tools/
│   │   └── task_tools.py
│   ├── workflows/
│   │   ├── engine.py
│   │   └── task_workflows.py
│   ├── agent.py
│   ├── database.py
│   ├── main.py
│   └── models.py
├── tests/
├── .env.example
├── .gitignore
├── pytest.ini
├── requirements.txt
└── README.md
```

---

## Getting Started | 快速开始

### 1. Clone the repository | 克隆项目

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd openflow-ai
```

### 2. Create a virtual environment | 创建虚拟环境

```bash
python -m venv .venv
```

Activate it:

**Windows PowerShell**

```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

### 3. Install dependencies | 安装依赖

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables | 配置环境变量

Create a `.env` file in the project root directory.

在项目根目录创建 `.env` 文件。

Add your DeepSeek API key:

```env
DEEPSEEK_API_KEY=your_api_key_here
```

Replace `your_api_key_here` with your own API key.

请将 `your_api_key_here` 替换为你自己的 API Key。

**Important | 注意：**

- Never commit your `.env` file or expose your API key.
- Do not share your API key publicly.
- `.env` should remain excluded by `.gitignore`.

- 不要将 `.env` 文件或 API Key 提交到 GitHub。
- 不要公开分享 API Key。
- 确保 `.env` 已被 `.gitignore` 排除。

### 5. Run the application | 启动项目

```bash
uvicorn app.main:app --reload
```

Open the following URLs in your browser:

| Page | URL |
|---|---|
| Web Interface | http://127.0.0.1:8000 |
| API Documentation | http://127.0.0.1:8000/docs |
| Health Check | http://127.0.0.1:8000/api/health |

---

## API Overview | API 接口概览

| Endpoint | Method | Description |
|---|---|---|
| `/api/tasks` | GET | List tasks / 查询任务 |
| `/api/tasks` | POST | Create a task / 创建任务 |
| `/api/tasks/{task_id}` | PATCH | Update a task / 更新任务 |
| `/api/tasks/{task_id}` | DELETE | Delete a task / 删除任务 |
| `/api/ai/summarize` | POST | Summarize text / 文本摘要 |
| `/api/agent/chat` | POST | Chat with AI Agent / AI 智能体对话 |
| `/api/workflows/run` | POST | Execute a workflow / 执行工作流 |
| `/api/health` | GET | Health check / 健康检查 |

---

## Running Tests | 运行测试

Run the complete test suite:

```bash
pytest -v
```

The project includes tests for:

- AI Agent and tool execution
- Task tools
- Task workflow functions
- Workflow engine

项目测试覆盖 AI Agent、工具执行、任务工作流和工作流引擎等模块。

---

## License | 许可证

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

本项目采用 MIT 开源许可证，详情请查看 [LICENSE](LICENSE) 文件。