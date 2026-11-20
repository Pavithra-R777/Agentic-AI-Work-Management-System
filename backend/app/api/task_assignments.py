from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.task_assignment import TaskAssignment
from app.models.task import Task
from app.models.employee import Employee
from app.schemas.task_assignment import (
    TaskAssignmentCreate,
    TaskAssignmentUpdate,
    TaskAssignmentResponse,
)

router = APIRouter(
    prefix="/task-assignments",
    tags=["Task Assignments"]
)


def validate_references(db: Session, task_id: int, employee_id: int):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID {task_id} not found"
        )

    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID {employee_id} not found"
        )


@router.post(
    "/",
    response_model=TaskAssignmentResponse,
    status_code=status.HTTP_201_CREATED
)
def create_task_assignment(
    assignment: TaskAssignmentCreate,
    db: Session = Depends(get_db)
):
    validate_references(db, assignment.task_id, assignment.employee_id)

    existing_assignment = db.query(TaskAssignment).filter(
        TaskAssignment.task_id == assignment.task_id,
        TaskAssignment.employee_id == assignment.employee_id
    ).first()

    if existing_assignment:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This employee is already assigned to this task"
        )

    new_assignment = TaskAssignment(**assignment.model_dump())

    db.add(new_assignment)
    db.commit()
    db.refresh(new_assignment)

    return new_assignment


@router.get("/", response_model=list[TaskAssignmentResponse])
def get_task_assignments(db: Session = Depends(get_db)):
    return db.query(TaskAssignment).all()


@router.get("/{assignment_id}", response_model=TaskAssignmentResponse)
def get_task_assignment(assignment_id: int, db: Session = Depends(get_db)):
    assignment = db.query(TaskAssignment).filter(
        TaskAssignment.id == assignment_id
    ).first()

    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task assignment not found"
        )

    return assignment


@router.put("/{assignment_id}", response_model=TaskAssignmentResponse)
def update_task_assignment(
    assignment_id: int,
    updated_data: TaskAssignmentUpdate,
    db: Session = Depends(get_db)
):
    assignment = db.query(TaskAssignment).filter(
        TaskAssignment.id == assignment_id
    ).first()

    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task assignment not found"
        )

    validate_references(
        db,
        updated_data.task_id,
        updated_data.employee_id
    )

    duplicate = db.query(TaskAssignment).filter(
        TaskAssignment.task_id == updated_data.task_id,
        TaskAssignment.employee_id == updated_data.employee_id,
        TaskAssignment.id != assignment_id
    ).first()

    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This employee is already assigned to this task"
        )

    update_data = updated_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(assignment, key, value)

    db.commit()
    db.refresh(assignment)

    return assignment


@router.delete("/{assignment_id}")
def delete_task_assignment(
    assignment_id: int,
    db: Session = Depends(get_db)
):
    assignment = db.query(TaskAssignment).filter(
        TaskAssignment.id == assignment_id
    ).first()

    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task assignment not found"
        )

    db.delete(assignment)
    db.commit()

    return {"message": "Task assignment deleted successfully"}