
import json
from app.services.ai_service import get_ai_client, get_model
from app.workflows.task_workflows import build_task_workflow_engine
from app.tools.task_tools import TOOLS
from app.tools import task_tools



MODEL = get_model()

SYSTEM_PROMPT = """
You are OpenFlow AI, a helpful task assistant.

Rules:
1. Use list_tasks when the user asks about existing tasks.
2. Use create_task when the user explicitly requests a new task.
3. Never claim a task was created unless the tool succeeds.
4. Do not create tasks for unrelated requests.
5. Answer the user in the language they use.
"""

def summarize_task_list(tasks: list[dict]) -> str:
    """一句话摘要。分组与计数全部由 Python 算，明细交给前端卡片渲染，避免重复。"""
    if not tasks:
        return "当前还没有任何任务。"

    done = sum(1 for t in tasks if t.get("done"))
    todo = len(tasks) - done

    parts = []
    if todo:
        parts.append(f"{todo} 项待完成")
    if done:
        parts.append(f"{done} 项已完成")

    return f"你的任务清单如下，共 {len(tasks)} 项：{'、'.join(parts)}。"


def run_tool(name: str, arguments: dict):
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a JSON object")

    result_json = task_tools.run_tool(
        name,
        json.dumps(arguments, ensure_ascii=False),
    )

    return json.loads(result_json)

def run_agent(message: str) -> str | dict:
    if not isinstance(message, str) or not message.strip():
        raise ValueError("消息不能为空")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message.strip()},
    ]

    task_snapshot = None

    for _ in range(5):
        response = get_ai_client().chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": tool["name"],
                        "description": tool["description"],
                        "parameters": tool["parameters"],
                    },
                }
                for tool in TOOLS
            ],
            tool_choice="auto",
            # Keep tool calling in non-thinking mode.
            extra_body={"thinking": {"type": "disabled"}},
        )

        assistant_message = response.choices[0].message

        # Preserve the assistant message and any tool calls.
        messages.append(
            assistant_message.model_dump(exclude_none=True)
        )

        tool_calls = assistant_message.tool_calls or []

        if not tool_calls:
            if task_snapshot is not None:
                # 空列表只回一句话，不传 tasks，避免前端再渲染一张空卡片
                if not task_snapshot:
                    return {"reply": summarize_task_list(task_snapshot)}

                return {
                    "reply": summarize_task_list(task_snapshot),
                    "tasks": task_snapshot,
                }
            return assistant_message.content or ""

        for tool_call in tool_calls:
            try:
                arguments = json.loads(
                    tool_call.function.arguments
                )

                if not isinstance(arguments, dict):
                    raise ValueError(
                        "Tool arguments must be a JSON object."
                    )

                result = run_tool(
                    tool_call.function.name,
                    arguments,
                )

                tool_result = {
                    "ok": True,
                    "result": result,
                }

            except (ValueError, TypeError, json.JSONDecodeError) as exc:
                tool_result = {
                    "ok": False,
                    "error": str(exc),
                }

            except Exception:
                tool_result = {
                    "ok": False,
                    "error": "The tool failed to execute.",
                }

            if tool_call.function.name == "list_tasks" and tool_result.get("ok"):
                task_snapshot = (tool_result.get("result") or {}).get("tasks") or []

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(
                        tool_result,
                        ensure_ascii=False,
                    ),
                }
            )

    raise RuntimeError(
        "Agent reached the maximum tool-call rounds."
    )

WORKFLOW_ACTIONS = {
    "list_tasks",
    "create_task",
    "count_tasks",
    "count_incomplete_tasks",
}


WORKFLOW_PLANNER_PROMPT = """
You are the workflow planner for OpenFlow AI.

Return only a valid JSON object in this format:
{
  "steps": [
    {
      "action": "list_tasks",
      "arguments": {},
      "save_as": "tasks"
    }
  ]
}

Available actions:
1. list_tasks
   Arguments: {}
   Returns all tasks.

2. create_task
   Arguments: {"title": "task title"}
   Only use when the user explicitly asks to create a task.

3. count_tasks
   Arguments: {"tasks": {"$ref": "tasks"}}
   Counts completed and incomplete tasks from a previous step.

4. count_incomplete_tasks
   Arguments: {}
   Counts tasks by reading the database.

Rules:
- Use only the four listed actions.
- Use save_as to save a step result.
- Use {"$ref": "name"} to reference a result saved by an earlier step.
- Never reference a result before it has been saved.
- Do not invent action names or arguments.
- Use at most 10 steps.
- Do not create tasks unless explicitly requested.
- If the request cannot be handled by these actions, return {"steps": []}.
- Output valid JSON only.
"""


def validate_workflow_plan(plan: dict) -> list[dict]:
    """Validate a workflow plan before any action is executed."""

    if not isinstance(plan, dict) or set(plan) != {"steps"}:
        raise ValueError("Invalid workflow plan format.")

    steps = plan["steps"]

    if not isinstance(steps, list) or not steps:
        raise ValueError("No executable workflow was generated.")

    if len(steps) > 10:
        raise ValueError("Workflow cannot exceed 10 steps.")

    saved_names = set()
    validated_steps = []

    def check_references(value):
        if isinstance(value, dict):
            if "$ref" in value:
                if set(value) != {"$ref"}:
                    raise ValueError(
                        "Invalid workflow reference format."
                    )

                ref = value["$ref"]

                if not isinstance(ref, str) or ref not in saved_names:
                    raise ValueError(
                        "Workflow contains an invalid or forward reference."
                    )

                return

            for item in value.values():
                check_references(item)

        elif isinstance(value, list):
            for item in value:
                check_references(item)

    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            raise ValueError(f"Step {index} must be an object.")

        if not set(step).issubset({"action", "arguments", "save_as"}):
            raise ValueError(f"Step {index} contains unexpected fields.")

        action = step.get("action")
        arguments = step.get("arguments", {})
        save_as = step.get("save_as")

        if not isinstance(action, str) or action not in WORKFLOW_ACTIONS:
            raise ValueError(f"Step {index} uses an unauthorized action.")

        if not isinstance(arguments, dict):
            raise ValueError(f"Step {index} arguments must be an object.")

        allowed_arguments = {
            "list_tasks": set(),
            "create_task": {"title"},
            "count_tasks": {"tasks"},
            "count_incomplete_tasks": set(),
        }

        if set(arguments) != allowed_arguments[action]:
            raise ValueError(f"Step {index} has invalid arguments.")

        if action == "create_task":
            title = arguments["title"]
            if (
                not isinstance(title, str)
                or not title.strip()
                or len(title) > 200
            ):
                raise ValueError("Invalid task title.")

        check_references(arguments)

        if save_as is not None:
            if (
                not isinstance(save_as, str)
                or not save_as
                or len(save_as) > 50
                or not save_as.replace("_", "").isalnum()
                or save_as in saved_names
            ):
                raise ValueError(
                    f"Step {index} has an invalid save_as name."
                )
            saved_names.add(save_as)

        validated_steps.append({
            "action": action,
            "arguments": arguments,
            **({"save_as": save_as} if save_as is not None else {}),
        })

    return validated_steps


def plan_workflow(message: str) -> dict:
    """Ask DeepSeek to plan a workflow without executing actions."""
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Message cannot be empty.")

    response = get_ai_client().chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": WORKFLOW_PLANNER_PROMPT},
            {"role": "user", "content": message.strip()},
        ],
        response_format={"type": "json_object"},
        extra_body={"thinking": {"type": "disabled"}},
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("The AI returned an empty workflow plan.")

    try:
        plan = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("The AI returned invalid JSON.") from exc

    if not isinstance(plan, dict):
        raise ValueError("The AI workflow plan must be a JSON object.")

    raw_steps = plan.get("steps")

    if not isinstance(raw_steps, list) or not raw_steps:
        raise ValueError(
            "The AI did not generate executable workflow steps. "
            "Please describe a supported task-management operation."
        )

    steps = validate_workflow_plan(plan)

    return {"steps": steps}



def run_workflow_request(message: str) -> dict:
    """Plan, validate, and execute a workflow request."""

    plan = plan_workflow(message)
    engine = build_task_workflow_engine()
    result = engine.run(plan["steps"])

    return {
        "plan": plan,
        "execution": result,
    }
