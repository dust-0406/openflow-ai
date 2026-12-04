
from app.tools.task_tools import list_tasks as get_tasks_result, create_task
from app.workflows.engine import WorkflowEngine


def list_tasks_for_workflow():
    """Return a plain task list for workflow execution."""
    result = get_tasks_result()
    return result["tasks"]


def count_tasks(tasks: list[dict]):
    """Count completed and incomplete tasks from a supplied list."""
    if not isinstance(tasks, list):
        raise ValueError("Tasks must be a list.")

    for task in tasks:
        if not isinstance(task, dict):
            raise ValueError("Each task must be a dictionary.")

        if "done" not in task:
            raise ValueError("Each task must contain a done field.")

        if type(task["done"]) is not bool:
            raise ValueError("Task done field must be a boolean.")

    return {
        "total_tasks": len(tasks),
        "incomplete_tasks": sum(1 for task in tasks if not task["done"]),
        "completed_tasks": sum(1 for task in tasks if task["done"]),
    }


def count_incomplete_tasks():
    """Count tasks that are not completed."""
    tasks = get_tasks_result()["tasks"]
    return count_tasks(tasks)


def build_task_workflow_engine():
    """Create an engine with approved task actions."""
    engine = WorkflowEngine(max_steps=10)

    engine.register_action("count_tasks", count_tasks)
    engine.register_action("list_tasks", list_tasks_for_workflow)
    engine.register_action("create_task", create_task)
    engine.register_action("count_incomplete_tasks", count_incomplete_tasks)

    return engine
