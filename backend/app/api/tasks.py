from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.task import Task
from app.models.project import Project
from app.schemas.task import TaskCreate, TaskResponse

from app.schemas.task_update import TaskUpdate
from app.models.task_assignment import TaskAssignment
from app.models.agent_activity import AgentActivity


def sync_project_status(db: Session, project_id: int):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project or project.status in ["On Hold", "Cancelled", "cancelled"]:
        return
    task_count = db.query(Task).filter(Task.project_id == project_id).count()
    completed_count = db.query(Task).filter(
        Task.project_id == project_id,
        Task.status.in_(["Completed", "completed"])
    ).count()
    if task_count > 0 and completed_count == task_count:
        project.status = "Completed"
    elif completed_count < task_count and project.status == "Completed":
        project.status = "In Progress"

router = APIRouter(
    prefix="/tasks",
    tags=["Tasks"]
)


# Add a new task
@router.post("/", response_model=TaskResponse)
def create_task(
    task: TaskCreate,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == task.project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    new_task = Task(**task.model_dump())

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    return new_task


# Retrieve all tasks
@router.get("/", response_model=list[TaskResponse])
def get_tasks(db: Session = Depends(get_db)):
    tasks = db.query(Task).all()
    return tasks


# Retrieve one task using ID
@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    task = db.query(Task).filter(
        Task.id == task_id
    ).first()

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    return task
# Update a task
@router.put("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: Session = Depends(get_db)
):
    task = db.query(Task).filter(
        Task.id == task_id
    ).first()

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    update_data = task_data.model_dump(exclude_unset=True)
    old_project_id = task.project_id

    if "project_id" in update_data:
        project = db.query(Project).filter(
            Project.id == update_data["project_id"]
        ).first()

        if not project:
            raise HTTPException(
                status_code=404,
                detail="Project not found"
            )

    for key, value in update_data.items():
        setattr(task, key, value)

    sync_project_status(db, old_project_id)
    sync_project_status(db, task.project_id)
    db.commit()
    db.refresh(task)

    return task

# Delete a task
@router.delete("/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    task = db.query(Task).filter(
        Task.id == task_id
    ).first()

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    related_assignment = db.query(TaskAssignment).filter(
        TaskAssignment.task_id == task_id
    ).first()

    related_activity = db.query(AgentActivity).filter(
        AgentActivity.task_id == task_id
    ).first()

    if related_assignment or related_activity:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete task because related records exist"
        )

    # Preserve audit history by marking the task cancelled instead of physically deleting it.
    task.status = "Cancelled"
    sync_project_status(db, task.project_id)
    db.commit()

    return {
        "message": "Task cancelled and removed from active work",
        "task_id": task_id
    }