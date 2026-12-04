
from app.workflows.engine import WorkflowEngine
import pytest


def test_workflow_executes_multiple_steps():
    # 1. 创建工作流引擎
    engine = WorkflowEngine()

    # 2. 注册两个测试动作
    def get_numbers():
        return [1, 2, 3, 4, 5]

    def calculate_sum(numbers):
        return sum(numbers)

    engine.register_action("get_numbers", get_numbers)
    engine.register_action("calculate_sum", calculate_sum)

    # 3. 定义工作流
    steps = [
        {
            "action": "get_numbers",
            "save_as": "numbers",
        },
        {
            "action": "calculate_sum",
            "arguments": {
                "numbers": {"$ref": "numbers"}
            },
            "save_as": "total",
        },
    ]

    # 4. 执行工作流
    result = engine.run(steps)

    # 5. 验证执行结果
    assert result["status"] == "success"
    assert result["completed_steps"] == 2
    assert result["context"]["numbers"] == [1, 2, 3, 4, 5]
    assert result["context"]["total"] == 15



def test_workflow_stops_when_action_is_not_registered():
    engine = WorkflowEngine()

    steps = [
        {
            "action": "unknown_action",
            "arguments": {},
        }
    ]

    result = engine.run(steps)

    assert result["status"] == "failed"
    assert result["completed_steps"] == 0
    assert result["results"][0]["status"] == "failed"
    assert result["results"][0]["error"] == "Action is not registered."


def test_workflow_fails_when_reference_does_not_exist():
    engine = WorkflowEngine()

    def calculate_sum(numbers):
        return sum(numbers)

    engine.register_action("calculate_sum", calculate_sum)

    steps = [
        {
            "action": "calculate_sum",
            "arguments": {
                "numbers": {"$ref": "missing_data"}
            },
        }
    ]

    result = engine.run(steps)

    assert result["status"] == "failed"
    assert result["completed_steps"] == 0
    assert result["results"][0]["status"] == "failed"
    assert result["results"][0]["error"] == (
        "Workflow reference not found."
    )

def test_workflow_rejects_too_many_steps():
    engine = WorkflowEngine(max_steps=2)

    def do_nothing():
        return "done"

    engine.register_action("do_nothing", do_nothing)

    steps = [
        {"action": "do_nothing"},
        {"action": "do_nothing"},
        {"action": "do_nothing"},
    ]

    result = engine.run(steps)

    assert result["status"] == "failed"
    assert result["completed_steps"] == 0
    assert result["results"][0]["error"] == (
        "A workflow can contain at most 2 steps."
    )

def test_workflow_rejects_unsupported_step_fields():
    engine = WorkflowEngine()

    steps = [
        {
            "action": "list_tasks",
            "arguments": {},
            "unknown_field": "unexpected",
        }
    ]

    result = engine.run(steps)

    assert result["status"] == "failed"
    assert result["results"][0]["error"] == (
        "Step 1 contains unsupported fields."
    )

def test_workflow_rejects_duplicate_save_as():
    engine = WorkflowEngine()

    def get_data():
        return [1, 2, 3]

    engine.register_action("get_data", get_data)

    steps = [
        {
            "action": "get_data",
            "save_as": "data",
        },
        {
            "action": "get_data",
            "save_as": "data",
        },
    ]

    result = engine.run(steps)

    assert result["status"] == "failed"
    assert result["completed_steps"] == 1
    assert result["results"][1]["error"] == (
        "Step 2 has an invalid or duplicate save_as."
    )

def test_workflow_rejects_empty_steps():
    engine = WorkflowEngine()

    result = engine.run([])

    assert result["status"] == "failed"
    assert result["completed_steps"] == 0
    assert result["results"][0]["error"] == (
        "Workflow steps cannot be empty."
    )

def test_workflow_strips_action_name_whitespace():
    engine = WorkflowEngine()

    def get_data():
        return "success"

    engine.register_action("get_data", get_data)

    steps = [
        {
            "action": " get_data ",
        }
    ]

    result = engine.run(steps)

    assert result["status"] == "success"
    assert result["completed_steps"] == 1
    assert result["results"][0]["output"] == "success"

def test_workflow_rejects_reference_with_extra_fields():
    engine = WorkflowEngine()
    engine.register_action(
        "test_action",
        lambda **kwargs: kwargs
    )

    result = engine.run([
        {
            "action": "test_action",
            "arguments": {
                "value": {
                    "$ref": "missing",
                    "extra": "unexpected"
                }
            }
        }
    ])

    assert result["status"] == "failed"
    assert "Invalid workflow reference format." in result["results"][0]["error"]


def test_workflow_rejects_non_string_reference():
    engine = WorkflowEngine()
    engine.register_action(
        "test_action",
        lambda **kwargs: kwargs
    )

    result = engine.run([
        {
            "action": "test_action",
            "arguments": {
                "value": {"$ref": 123}
            }
        }
    ])

    assert result["status"] == "failed"
    assert "Workflow reference not found." in result["results"][0]["error"]