
from fastapi import APIRouter, HTTPException
from app.models import TaskInput
from app import database


router = APIRouter()

@router.get("/api/tasks")
def get_tasks():
    return database.get_all_tasks()


@router.post("/api/tasks", status_code=201)
def create_task(task: TaskInput):
    title = task.title.strip()

    if not title:
        raise HTTPException(
            status_code=400,
            detail="Task title cannot be empty",
        )

    return database.add_task(title)


@router.patch("/api/tasks/{task_id}")
def update_task(task_id: int):
    task = database.toggle_task(task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    return task


@router.delete("/api/tasks/{task_id}")
def delete_task(task_id: int):
    task = database.remove_task(task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    return task
