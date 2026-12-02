from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.task_assignment import TaskAssignment
from app.models.task import Task
from app.models.employee import Employee
from app.agents.time_awareness import TimeAwareness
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



@router.post("/reassign/{task_id}/{employee_id}")
def reassign_task(task_id: int, employee_id: int, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    employee = db.query(Employee).filter(
        Employee.id == employee_id,
        Employee.availability.is_(True),
        Employee.employment_status == "Active",
    ).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if not employee:
        raise HTTPException(status_code=400, detail="Employee is not active or available")

    active = db.query(TaskAssignment).filter(
        TaskAssignment.task_id == task_id,
        TaskAssignment.assignment_status.in_(["Assigned", "In Progress"])
    ).order_by(TaskAssignment.assigned_at.desc()).first()

    if active and active.employee_id == employee_id:
        raise HTTPException(status_code=409, detail="Employee is already assigned")

    if not TimeAwareness.available_for_task(db, employee_id, task):
        raise HTTPException(status_code=400, detail="Employee is not available for this task window")

    if active and active.employee and (active.employee.current_workload or 0) > 0:
        active.employee.current_workload -= 1
        active.assignment_status = "Reassigned"

    new_assignment = TaskAssignment(
        task_id=task_id,
        employee_id=employee_id,
        assignment_status="Assigned",
        allocation_score=None,
    )
    employee.current_workload = (employee.current_workload or 0) + 1
    db.add(new_assignment)
    db.add(AgentActivity(
        agent_name="Manager",
        activity_type="manual_reassignment",
        description=f"Task '{task.title}' manually reassigned to {employee.name}",
        task_id=task_id,
        employee_id=employee_id,
        project_id=task.project_id,
        activity_result={"decision":"MANUAL_REASSIGN","employee_id":employee_id},
        status="Completed",
    ))
    db.commit()
    db.refresh(new_assignment)
    return {"message":"Task reassigned successfully","assignment_id":new_assignment.id,"employee_id":employee_id}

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