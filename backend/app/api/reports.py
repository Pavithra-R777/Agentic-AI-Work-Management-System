from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.database import get_db
from app.models.employee import Employee
from app.models.project import Project
from app.models.task import Task
from app.models.task_assignment import TaskAssignment
from app.models.agent_activity import AgentActivity

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/summary")
def get_reports_summary(db: Session = Depends(get_db)):
    """
    Generate an overall work management report.

    Includes:
    - Project statistics
    - Task statistics
    - Task status distribution
    - Task priority distribution
    - Employee workload summary
    - Agent activity summary
    """

    # ---------------------------------------------------------
    # PROJECT SUMMARY
    # ---------------------------------------------------------
    total_projects = db.query(func.count(Project.id)).scalar() or 0

    completed_projects = (
        db.query(func.count(Project.id))
        .filter(func.lower(Project.status) == "completed")
        .scalar()
        or 0
    )

    in_progress_projects = (
        db.query(func.count(Project.id))
        .filter(func.lower(Project.status) == "in progress")
        .scalar()
        or 0
    )

    # ---------------------------------------------------------
    # TASK SUMMARY
    # ---------------------------------------------------------
    active_task_filter = func.lower(Task.status) != "cancelled"

    total_tasks = (
        db.query(func.count(Task.id))
        .filter(active_task_filter)
        .scalar()
        or 0
    )

    completed_tasks = (
        db.query(func.count(Task.id))
        .filter(
            func.lower(Task.status) == "completed",
            active_task_filter,
        )
        .scalar()
        or 0
    )

    pending_tasks = (
        db.query(func.count(Task.id))
        .filter(
            func.lower(Task.status) == "pending",
            active_task_filter,
        )
        .scalar()
        or 0
    )

    in_progress_tasks = (
        db.query(func.count(Task.id))
        .filter(
            func.lower(Task.status) == "in progress",
            active_task_filter,
        )
        .scalar()
        or 0
    )

    task_completion_percentage = (
        round((completed_tasks / total_tasks) * 100, 2)
        if total_tasks
        else 0
    )

    # ---------------------------------------------------------
    # TASK STATUS DISTRIBUTION
    # ---------------------------------------------------------
    status_rows = (
        db.query(
            Task.status,
            func.count(Task.id).label("count")
        )
        .filter(active_task_filter)
        .group_by(Task.status)
        .all()
    )

    task_status_distribution = [
        {
            "status": status,
            "count": count
        }
        for status, count in status_rows
    ]

    # ---------------------------------------------------------
    # TASK PRIORITY DISTRIBUTION
    # ---------------------------------------------------------
    priority_rows = (
        db.query(
            Task.priority,
            func.count(Task.id).label("count")
        )
        .filter(active_task_filter)
        .group_by(Task.priority)
        .all()
    )

    task_priority_distribution = [
        {
            "priority": priority,
            "count": count
        }
        for priority, count in priority_rows
    ]

    # ---------------------------------------------------------
    # EMPLOYEE SUMMARY
    # ---------------------------------------------------------
    employees = db.query(Employee).all()

    employee_summary = []

    for employee in employees:
        assigned_tasks = (
            db.query(func.count(TaskAssignment.id))
            .filter(
                TaskAssignment.employee_id == employee.id,
            )
            .join(Task, Task.id == TaskAssignment.task_id)
            .filter(active_task_filter)
            .scalar()
            or 0
        )

        completed_assigned_tasks = (
            db.query(func.count(Task.id))
            .join(
                TaskAssignment,
                Task.id == TaskAssignment.task_id
            )
            .filter(
                TaskAssignment.employee_id == employee.id,
                func.lower(Task.status) == "completed",
                active_task_filter,
            )
            .scalar()
            or 0
        )

        employee_completion_percentage = (
            round(
                (completed_assigned_tasks / assigned_tasks) * 100,
                2
            )
            if assigned_tasks
            else 0
        )

        employee_summary.append(
            {
                "employee_id": employee.id,
                "employee_name": employee.name,
                "department": employee.department,
                "current_workload": employee.current_workload,
                "max_workload": employee.max_workload,
                "availability": employee.availability,
                "assigned_tasks": assigned_tasks,
                "completed_tasks": completed_assigned_tasks,
                "completion_percentage": employee_completion_percentage,
            }
        )

    # ---------------------------------------------------------
    # AGENT ACTIVITY SUMMARY
    # ---------------------------------------------------------
    total_agent_activities = (
        db.query(func.count(AgentActivity.id)).scalar()
        or 0
    )

    agent_activity_rows = (
        db.query(
            AgentActivity.agent_name,
            func.count(AgentActivity.id).label("count")
        )
        .group_by(AgentActivity.agent_name)
        .all()
    )

    agent_activity_distribution = [
        {
            "agent_name": agent_name,
            "activity_count": count
        }
        for agent_name, count in agent_activity_rows
    ]

    # ---------------------------------------------------------
    # FINAL REPORT
    # ---------------------------------------------------------
    return {
        "report_name": "Agentic AI Work Management Report",

        "projects": {
            "total": total_projects,
            "completed": completed_projects,
            "in_progress": in_progress_projects,
        },

        "tasks": {
            "total": total_tasks,
            "completed": completed_tasks,
            "pending": pending_tasks,
            "in_progress": in_progress_tasks,
            "completion_percentage": task_completion_percentage,
        },

        "task_status_distribution": task_status_distribution,

        "task_priority_distribution": task_priority_distribution,

        "employees": {
            "total": len(employees),
            "details": employee_summary,
        },

        "agent_activities": {
            "total": total_agent_activities,
            "by_agent": agent_activity_distribution,
        },
    }