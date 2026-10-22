
from app.database import get_all_tasks, add_task


def list_tasks():
    """Return all tasks."""
    return get_all_tasks()


def create_task(title: str):
    """Create a new task."""
    title = title.strip()

    if not title:
        raise ValueError("Task title cannot be empty.")

    if len(title) > 200:
        raise ValueError("Task title cannot exceed 200 characters.")

    return add_task(title)
