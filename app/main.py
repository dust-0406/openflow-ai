
import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.tasks import router as tasks_router
from app.models import SummaryRequest, AgentChatRequest, WorkflowRequest
from app.services import summarizer


# 1. 初始化 FastAPI 应用
app = FastAPI(
    title="OpenFlow AI",
    description="An open-source AI automation platform",
    version="0.1.0",
)

# 2. 注册任务路由
app.include_router(tasks_router)


# 3. 配置前端模板和静态文件
BASE_DIR = Path(__file__).resolve().parent

templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)

app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static",
)


# 4. 首页
@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
    )


# 5. AI 文本总结
@app.post("/api/ai/summarize")
def summarize(request: SummaryRequest):
    return summarizer.summarize_text(request.text)


# 6. Agent 聊天
@app.post("/api/agent/chat")
def agent_chat(request: AgentChatRequest):
    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty.",
        )

    try:
        from app.agent import run_agent

        result = run_agent(message)

        if isinstance(result, dict):
            return result

        return {"reply": result}

    except Exception:
        logging.exception("Agent chat request failed")

        raise HTTPException(
            status_code=502,
            detail="DeepSeek Agent 请求失败，请检查 API 配置并查看终端日志。",
        )


# 7. 工作流执行
@app.post("/api/workflows/run")
def run_workflow_api(request: WorkflowRequest):
    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty.",
        )

    try:
        from app.agent import run_workflow_request

        result = run_workflow_request(message)

        execution = result.get("execution")

        if not isinstance(execution, dict):
            raise RuntimeError("Invalid workflow execution response.")

        if execution.get("status") != "success":
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Workflow execution failed.",
                    "execution": execution,
                },
            )

        return result

    except HTTPException:
        raise

    except ValueError as exc:
        logging.warning("Workflow validation failed: %s", exc)

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception:
        logging.exception("Unexpected workflow request failure")

        raise HTTPException(
            status_code=502,
            detail="Workflow request failed. Please check the server logs.",
        )


# 8. 健康检查
@app.get("/api/health")
def health():
    return {
        "status": "healthy",
        "project": "OpenFlow AI",
        "database": "sqlite",
    }


# 9. 本地启动入口
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )
