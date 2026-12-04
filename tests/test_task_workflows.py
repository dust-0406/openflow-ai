import pytest
from app.workflows import task_workflows
from app.workflows.task_workflows import count_tasks

def test_count_tasks_counts_completed_and_incomplete():
    tasks = [
        {"id": 1, "title": "Task 1", "done": True},
        {"id": 2, "title": "Task 2", "done": False},
        {"id": 3, "title": "Task 3", "done": False},
    ]

    result = count_tasks(tasks)

    assert result == {
        "total_tasks": 3,
        "incomplete_tasks": 2,
        "completed_tasks": 1,
    }


def test_count_tasks_handles_empty_list():
    result = count_tasks([])

    assert result == {
        "total_tasks": 0,
        "incomplete_tasks": 0,
        "completed_tasks": 0,
    }


@pytest.mark.parametrize(
    "invalid_tasks",
    [
        None,
        "tasks",
        123,
        {"id": 1, "done": True},
    ],
)
def test_count_tasks_rejects_non_list_input(invalid_tasks):
    with pytest.raises(ValueError):
        count_tasks(invalid_tasks)


def test_count_tasks_rejects_non_dict_task():
    with pytest.raises(ValueError):
        count_tasks([None])


def test_count_tasks_rejects_missing_done_field():
    with pytest.raises(ValueError):
        count_tasks([
            {"id": 1, "title": "Task 1"}
        ])


def test_count_tasks_rejects_non_boolean_done():
    with pytest.raises(ValueError):
        count_tasks([
            {"id": 1, "title": "Task 1", "done": "yes"}
        ])

def test_build_task_workflow_engine_registers_all_actions():
    engine = task_workflows.build_task_workflow_engine()

    assert set(engine.actions.keys()) == {
        "count_tasks",
        "list_tasks",
        "create_task",
        "count_incomplete_tasks",
    }

def test_count_incomplete_tasks_reuses_input_validation(monkeypatch):
    monkeypatch.setattr(
        task_workflows,
        "get_tasks_result",
        lambda: {"tasks": [{"id": 1}]},
    )

    with pytest.raises(ValueError):
        task_workflows.count_incomplete_tasks()

def test_count_incomplete_tasks_counts_correctly(monkeypatch):
    monkeypatch.setattr(
        task_workflows,
        "get_tasks_result",
        lambda: {
            "tasks": [
                {"id": 1, "title": "Task 1", "done": False},
                {"id": 2, "title": "Task 2", "done": True},
            ]
        },
    )

    result = task_workflows.count_incomplete_tasks()

    assert result == {
        "total_tasks": 2,
        "incomplete_tasks": 1,
        "completed_tasks": 1,
    }


def test_count_incomplete_tasks_handles_empty_list(monkeypatch):
    monkeypatch.setattr(
        task_workflows,
        "get_tasks_result",
        lambda: {"tasks": []},
    )

    result = task_workflows.count_incomplete_tasks()

    assert result == {
        "total_tasks": 0,
        "incomplete_tasks": 0,
        "completed_tasks": 0,
    }


def test_list_tasks_then_count_tasks_workflow(monkeypatch):
    from app.workflows import task_workflows

    # 模拟数据库中的任务
    monkeypatch.setattr(
        task_workflows,
        "get_tasks_result",
        lambda: {
            "tasks": [
                {"id": 1, "title": "Learn Python", "done": False},
                {"id": 2, "title": "Build OpenFlow", "done": True},
                {"id": 3, "title": "Read a book", "done": False},
            ]
        },
    )

    engine = task_workflows.build_task_workflow_engine()

    steps = [
        {
            "action": "list_tasks",
            "arguments": {},
            "save_as": "tasks",
        },
        {
            "action": "count_tasks",
            "arguments": {"tasks": {"$ref": "tasks"}},
            "save_as": "task_counts",
        },
    ]

    result = engine.run(steps)
    assert result["status"] == "success"
    assert result["context"]["task_counts"] == {
        "total_tasks": 3,
        "incomplete_tasks": 2,
        "completed_tasks": 1,
    }
