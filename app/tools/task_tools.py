
import json

from app import database


# 1. 向 AI 描述当前可用的工具
TOOLS = [
    {
        "type": "function",
        "name": "list_tasks",
        "description": "读取当前任务列表，包括任务编号、标题和完成状态。",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "create_task",
        "description": "创建一个新的任务。",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "新任务的标题",
                }
            },
            "required": ["title"],
            "additionalProperties": False,
        },
    },
]


# 2. 读取任务
def list_tasks():
    return {
        "tasks": database.get_all_tasks()
    }


# 3. 创建任务
def create_task(title: str):
    if not isinstance(title, str):
        raise ValueError("任务标题必须是字符串")

    title = title.strip()

    if not title:
        raise ValueError("任务标题不能为空")

    if len(title) > 200:
        raise ValueError("任务标题不能超过200个字符")

    try:
        return database.add_task(title)
    except database.DuplicateTaskError:
        raise ValueError("已存在同名任务，请更换标题")


# 4. 统一工具执行入口
def run_tool(name: str, arguments_json: str) -> str:
    # 检查工具名称
    if not isinstance(name, str):
        raise ValueError("工具名称必须是字符串")

    name = name.strip()

    if not name:
        raise ValueError("工具名称不能为空")

    # 检查 JSON 参数类型
    if not isinstance(arguments_json, str):
        raise ValueError("工具参数必须是 JSON 字符串")

    # 解析 JSON
    try:
        arguments = json.loads(arguments_json)
    except json.JSONDecodeError as exc:
        raise ValueError("工具参数不是有效的 JSON") from exc

    if not isinstance(arguments, dict):
        raise ValueError("工具参数必须是 JSON 对象")

    # 执行工具
    if name == "list_tasks":
        if arguments != {}:
            raise ValueError("list_tasks 不接受参数")

        result = list_tasks()

    elif name == "create_task":
        if set(arguments.keys()) != {"title"}:
            raise ValueError("create_task 参数不正确")

        if not isinstance(arguments["title"], str):
            raise ValueError("任务标题必须是字符串")

        result = create_task(arguments["title"])

    else:
        raise ValueError("不支持的工具名称")

    return json.dumps(result, ensure_ascii=False)
