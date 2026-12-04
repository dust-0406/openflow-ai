import json
import pytest
from app import agent
from app.services import ai_service

def test_run_tool_delegates_to_task_tools(monkeypatch):
    called = {}

    def fake_run_tool(name, arguments_json):
        called["name"] = name
        called["arguments"] = json.loads(arguments_json)

        return json.dumps(
            {"id": 1, "title": "学习 Python", "done": False},
            ensure_ascii=False,
        )

    monkeypatch.setattr(agent.task_tools, "run_tool", fake_run_tool)

    result = agent.run_tool(
        "create_task",
        {"title": "学习 Python"},
    )

    assert called["name"] == "create_task"
    assert called["arguments"] == {"title": "学习 Python"}

    assert result == {
        "id": 1,
        "title": "学习 Python",
        "done": False,
    }


def test_run_tool_rejects_non_dict_arguments():
    with pytest.raises(ValueError, match="Tool arguments must be a JSON object"):
        agent.run_tool("create_task", "学习 Python")




def test_run_tool_propagates_tool_error(monkeypatch):
    def fake_run_tool(name, arguments_json):
        raise ValueError("Invalid task title.")

    monkeypatch.setattr(agent.task_tools, "run_tool", fake_run_tool)

    with pytest.raises(ValueError, match="Invalid task title"):
        agent.run_tool("create_task", {"title": ""})


def test_run_tool_rejects_invalid_json_result(monkeypatch):
    def fake_run_tool(name, arguments_json):
        return "this is not valid JSON"

    monkeypatch.setattr(agent.task_tools, "run_tool", fake_run_tool)

    with pytest.raises(json.JSONDecodeError):
        agent.run_tool("list_tasks", {})

def test_get_client_requires_api_key(monkeypatch):
    ai_service.get_ai_client.cache_clear()

    monkeypatch.setattr(ai_service.os, "getenv", lambda key: None)

    with pytest.raises(RuntimeError, match="DEEPSEEK_API_KEY"):
        ai_service.get_ai_client()

    ai_service.get_ai_client.cache_clear()


def test_get_client_caches_client(monkeypatch):
    ai_service.get_ai_client.cache_clear()

    calls = []

    class FakeClient:
        pass

    def fake_openai(**kwargs):
        calls.append(kwargs)
        return FakeClient()

    monkeypatch.setattr(
        ai_service.os,
        "getenv",
        lambda key: "test-api-key"
    )
    monkeypatch.setattr(ai_service, "OpenAI", fake_openai)

    client1 = ai_service.get_ai_client()
    client2 = ai_service.get_ai_client()

    assert client1 is client2
    assert len(calls) == 1

    ai_service.get_ai_client.cache_clear()

@pytest.mark.parametrize(
    "invalid_action",
    [
        ["list_tasks"],
        {"name": "list_tasks"},
    ],
)

def test_validate_workflow_plan_rejects_non_string_action(invalid_action):
    plan = {
        "steps": [
            {
                "action": invalid_action,
                "arguments": {},
            }
        ]
    }

    with pytest.raises(ValueError, match="unauthorized action"):
        agent.validate_workflow_plan(plan)

@pytest.mark.parametrize(
    "invalid_save_as",
    [
        "",
        " ",
        "task-name",
        "task name",
        "a" * 51,
    ],
)
def test_validate_workflow_plan_rejects_invalid_save_as(invalid_save_as):
    plan = {
        "steps": [
            {
                "action": "list_tasks",
                "arguments": {},
                "save_as": invalid_save_as,
            }
        ]
    }

    with pytest.raises(ValueError, match="invalid save_as"):
        agent.validate_workflow_plan(plan)


def test_validate_workflow_plan_rejects_duplicate_save_as():
    plan = {
        "steps": [
            {
                "action": "list_tasks",
                "arguments": {},
                "save_as": "tasks",
            },
            {
                "action": "list_tasks",
                "arguments": {},
                "save_as": "tasks",
            },
        ]
    }

    with pytest.raises(ValueError, match="invalid save_as"):
        agent.validate_workflow_plan(plan)

def test_validate_workflow_plan_rejects_missing_reference():
    plan = {
        "steps": [
            {
                "action": "count_tasks",
                "arguments": {
                    "tasks": {"$ref": "missing_tasks"}
                },
            }
        ]
    }

    with pytest.raises(ValueError, match="invalid or forward reference"):
        agent.validate_workflow_plan(plan)

def test_validate_workflow_plan_rejects_forward_reference():
    plan = {
        "steps": [
            {
                "action": "count_tasks",
                "arguments": {
                    "tasks": {"$ref": "tasks"}
                },
            },
            {
                "action": "list_tasks",
                "arguments": {},
                "save_as": "tasks",
            },
        ]
    }

    with pytest.raises(ValueError, match="invalid or forward reference"):
        agent.validate_workflow_plan(plan)

def test_validate_workflow_plan_accepts_previous_reference():
    plan = {
        "steps": [
            {
                "action": "list_tasks",
                "arguments": {},
                "save_as": "tasks",
            },
            {
                "action": "count_tasks",
                "arguments": {
                    "tasks": {"$ref": "tasks"}
                },
            },
        ]
    }

    result = agent.validate_workflow_plan(plan)

    assert len(result) == 2
    assert result[0]["save_as"] == "tasks"
    assert result[1]["arguments"]["tasks"] == {"$ref": "tasks"}

@pytest.mark.parametrize(
    "invalid_arguments",
    [
        "title",
        ["title"],
        123,
        None,
    ],
)
def test_validate_workflow_plan_rejects_non_dict_arguments(
    invalid_arguments,
):
    plan = {
        "steps": [
            {
                "action": "list_tasks",
                "arguments": invalid_arguments,
            }
        ]
    }

    with pytest.raises(ValueError, match="arguments must be an object"):
        agent.validate_workflow_plan(plan)

@pytest.mark.parametrize(
    "action, arguments",
    [
        ("list_tasks", {"title": "test"}),
        ("create_task", {"title": "test", "id": 1}),
        ("count_tasks", {"tasks": {"$ref": "tasks"}, "id": 1}),
        ("count_incomplete_tasks", {"title": "test"}),
    ],
)
def test_validate_workflow_plan_rejects_extra_arguments(
    action,
    arguments,
):
    plan = {
        "steps": [
            {
                "action": action,
                "arguments": arguments,
            }
        ]
    }

    with pytest.raises(ValueError, match="invalid arguments"):
        agent.validate_workflow_plan(plan)

def test_validate_workflow_plan_rejects_missing_required_arguments():
    plan = {
        "steps": [
            {
                "action": "create_task",
                "arguments": {},
            }
        ]
    }

    with pytest.raises(ValueError, match="invalid arguments"):
        agent.validate_workflow_plan(plan)

@pytest.mark.parametrize(
    "invalid_title",
    [
        None,
        123,
        "",
        "   ",
        "a" * 201,
    ],
)
def test_validate_workflow_plan_rejects_invalid_task_title(invalid_title):
    plan = {
        "steps": [
            {
                "action": "create_task",
                "arguments": {
                    "title": invalid_title,
                },
            }
        ]
    }

    with pytest.raises(ValueError, match="Invalid task title"):
        agent.validate_workflow_plan(plan)

def test_validate_workflow_plan_accepts_200_character_title():
    plan = {
        "steps": [
            {
                "action": "create_task",
                "arguments": {
                    "title": "a" * 200,
                },
            }
        ]
    }

    result = agent.validate_workflow_plan(plan)

    assert result[0]["arguments"]["title"] == "a" * 200