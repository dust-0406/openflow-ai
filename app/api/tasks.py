
from fastapi import APIRouter, HTTPException
from app.models import TaskInput, TaskStatusInput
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

    try:
        return database.add_task(title)
    except database.DuplicateTaskError as exc:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "已存在同名任务",
                "task_id": exc.task_id,
            },
        )


@router.put("/api/tasks/{task_id}")
def update_task(task_id: int, payload: TaskStatusInput):
    task = database.set_task_done(task_id, payload.done)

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
