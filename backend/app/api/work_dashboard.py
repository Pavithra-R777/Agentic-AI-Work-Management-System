from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.task import Task
from app.models.project import Project
from app.models.task_assignment import TaskAssignment
from app.models.employee import Employee
from app.models.agent_activity import AgentActivity

router = APIRouter(prefix="/work", tags=["Autonomous Work View"])


@router.get("/tasks")
def get_task_dashboard(db: Session = Depends(get_db)):
    tasks = db.query(Task).order_by(Task.project_id, Task.deadline.asc()).all()
    result = []

    for task in tasks:
        assignment = (
            db.query(TaskAssignment)
            .filter(
                TaskAssignment.task_id == task.id,
                TaskAssignment.assignment_status.in_(["Assigned", "In Progress"]),
            )
            .order_by(TaskAssignment.assigned_at.desc())
            .first()
        )
        employee = (
            db.query(Employee).filter(Employee.id == assignment.employee_id).first()
            if assignment else None
        )
        decision = (
            db.query(AgentActivity)
            .filter(
                AgentActivity.task_id == task.id,
                AgentActivity.activity_type.in_([
                    "task_allocation",
                    "autonomous_reallocation",
                ]),
            )
            .order_by(AgentActivity.created_at.desc())
            .first()
        )

        result.append({
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "project_id": task.project_id,
            "project_name": task.project.name if task.project else f"Project #{task.project_id}",
            "status": task.status,
            "priority": task.priority,
            "start_date": task.start_date,
            "deadline": task.deadline,
            "estimated_hours": task.estimated_hours,
            "actual_hours": task.actual_hours,
            "assigned_employee": {
                "id": employee.id,
                "name": employee.name,
            } if employee else None,
            "assignment_status": assignment.assignment_status if assignment else None,
            "allocation_score": assignment.allocation_score if assignment else None,
            "decision_reason": decision.activity_result if decision else None,
            "decision_agent": decision.agent_name if decision else None,
            "decision_at": decision.created_at if decision else None,
        })

    return result
