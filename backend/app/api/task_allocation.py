from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.agents.task_allocation_agent import task_allocation_agent

from app.models.task_assignment import TaskAssignment
from app.models.employee import Employee
from app.models.task import Task
from app.models.agent_activity import AgentActivity
from app.models.notification import Notification

from app.schemas.task_allocation import (
    TaskAllocationResponse,
    TaskAllocationFeedback
)

router = APIRouter(
    prefix="/agents/task-allocation",
    tags=["Task Allocation Agent"]
)


@router.post(
    "/allocate/{task_id}",
    response_model=TaskAllocationResponse
)
def allocate_task(
    task_id: int,
    db: Session = Depends(get_db)
):
    try:
        result = task_allocation_agent.allocate_task(db, task_id)
        return result

    except ValueError as error:
        task = db.query(Task).filter(Task.id == task_id).first()
        if task and task.project and task.project.manager_id:
            db.add(Notification(
                employee_id=task.project.manager_id,
                title="Manager action required: task not allocated",
                message=f"Task '{task.title}' could not be automatically allocated because no eligible employee was available. Please manually assign an active employee.",
                notification_type="Allocation Warning",
                is_read=False,
            ))
            db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Task allocation failed"
        )


@router.post("/feedback")
def submit_allocation_feedback(
    feedback: TaskAllocationFeedback,
    db: Session = Depends(get_db)
):
    assignment = (
        db.query(TaskAssignment)
        .filter(TaskAssignment.id == feedback.assignment_id)
        .first()
    )

    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task assignment not found"
        )

    if assignment.assignment_status == "Completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Feedback has already been submitted for this assignment"
        )

    if assignment.assignment_status not in ["Assigned", "In Progress"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Feedback cannot be submitted for this assignment status"
        )

    employee = (
        db.query(Employee)
        .filter(Employee.id == assignment.employee_id)
        .first()
    )

    task = (
        db.query(Task)
        .filter(Task.id == assignment.task_id)
        .first()
    )

    if not employee or not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated employee or task not found"
        )

    try:
        previous_status = assignment.assignment_status

        assignment.assignment_status = "Completed"
        task.status = "Completed"

        if previous_status in ["Assigned", "In Progress"]:
            employee.current_workload = max(
                0,
                (employee.current_workload or 0) - 1
            )

        feedback_activity = AgentActivity(
            agent_name="Epsilon-Greedy Task Allocation Agent",
            activity_type="allocation_feedback",
            description=(
                f"Feedback recorded for task '{task.title}' "
                f"assigned to {employee.name}"
            ),
            task_id=task.id,
            employee_id=employee.id,
            project_id=task.project_id,
            activity_result={
                "assignment_id": assignment.id,
                "reward": feedback.reward,
                "outcome": feedback.outcome,
                "employee_id": employee.id,
                "task_id": task.id
            },
            status="Completed"
        )

        db.add(feedback_activity)
        db.commit()

        return {
            "message": "Allocation feedback recorded successfully",
            "assignment_id": assignment.id,
            "employee_id": employee.id,
            "task_id": task.id,
            "reward": feedback.reward,
            "outcome": feedback.outcome
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to record allocation feedback"
        )