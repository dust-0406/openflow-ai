
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from app.tools.task_tools import list_tasks, create_task


load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")

if not api_key:
    raise RuntimeError(
        "DEEPSEEK_API_KEY is missing. "
        "Please configure it in your .env file."
    )

client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com",
)

MODEL = "deepseek-flash"

SYSTEM_PROMPT = """
You are OpenFlow AI, a helpful task assistant.

Rules:
1. Use list_tasks when the user asks about existing tasks.
2. Use create_task when the user explicitly requests a new task.
3. Never claim a task was created unless the tool succeeds.
4. Do not create tasks for unrelated requests.
5. Answer the user in the language they use.
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_tasks",
            "description": "Get all tasks from OpenFlow AI.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_task",
            "description": "Create a task with the specified title.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "The new task title.",
                    }
                },
                "required": ["title"],
            },
        },
    },
]


def run_tool(name: str, arguments: dict):
    """Execute only explicitly allowed tools."""

    if name == "list_tasks":
        if arguments:
            raise ValueError(
                "list_tasks does not accept arguments."
            )
        return list_tasks()

    if name == "create_task":
        if set(arguments) != {"title"}:
            raise ValueError("Invalid create_task arguments.")

        title = arguments["title"]

        if not isinstance(title, str):
            raise ValueError("Task title must be a string.")

        return create_task(title)

    raise ValueError(f"Unknown tool: {name}")


def run_agent(message: str) -> str:
    """Let DeepSeek choose and execute task tools."""

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Message cannot be empty.")

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": message.strip()},
    ]

    for _ in range(5):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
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
