
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.agents.monitoring_agent import monitoring_agent
from app.models.agent_activity import AgentActivity


router = APIRouter(
    prefix="/agents/monitoring",
    tags=["Monitoring Agent"],
)


@router.post("/run")
def run_monitoring(db: Session = Depends(get_db)):
    try:
        task_result = monitoring_agent.monitor_tasks(db)
        project_result = monitoring_agent.monitor_projects(db)

        return {
            "message": "Task and project monitoring completed successfully.",
            "task_monitoring": task_result,
            "project_monitoring": project_result,
        }

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Monitoring process failed. Check the backend logs.",
        )


# --------------------------------------------------
# TASK MONITORING HISTORY
# --------------------------------------------------

@router.get("/history")
def get_monitoring_history(
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    activities = (
        db.query(AgentActivity)
        .filter(
            AgentActivity.agent_name == "Monitoring Agent",
            AgentActivity.activity_type == "task_monitoring",
        )
        .order_by(AgentActivity.created_at.desc())
        .limit(limit)
        .all()
    )

    return {
        "total_records": len(activities),
        "history": [
            {
                "activity_id": activity.id,
                "task_id": activity.task_id,
                "employee_id": activity.employee_id,
                "project_id": activity.project_id,
                "description": activity.description,
                "result": activity.activity_result,
                "status": activity.status,
                "created_at": activity.created_at,
            }
            for activity in activities
        ],
    }


@router.get("/summary")
def get_monitoring_summary(db: Session = Depends(get_db)):
    activities = (
        db.query(AgentActivity)
        .filter(
            AgentActivity.agent_name == "Monitoring Agent",
            AgentActivity.activity_type == "task_monitoring",
        )
        .order_by(AgentActivity.created_at.desc())
        .all()
    )

    latest_by_task = {}

    for activity in activities:
        if activity.task_id not in latest_by_task:
            latest_by_task[activity.task_id] = activity

    latest_results = [
        activity.activity_result or {}
        for activity in latest_by_task.values()
    ]

    severity_counts = {
        "Critical": 0,
        "High": 0,
        "Medium": 0,
        "Low": 0,
        "Normal": 0,
    }

    for result in latest_results:
        severity = result.get("overall_severity", "Normal")

        if severity in severity_counts:
            severity_counts[severity] += 1

    latest_monitoring_time = max(
        (
            activity.created_at
            for activity in latest_by_task.values()
            if activity.created_at is not None
        ),
        default=None,
    )

    return {
        "monitored_tasks": len(latest_results),
        "tasks_with_risks": sum(
            1 for result in latest_results
            if result.get("monitoring_status") == "Risk Detected"
        ),
        "severity_distribution": severity_counts,
        "latest_monitoring_time": latest_monitoring_time,
    }


# --------------------------------------------------
# PROJECT MONITORING HISTORY
# --------------------------------------------------

@router.get("/projects/history")
def get_project_monitoring_history(
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    activities = (
        db.query(AgentActivity)
        .filter(
            AgentActivity.agent_name == "Monitoring Agent",
            AgentActivity.activity_type == "project_monitoring",
        )
        .order_by(AgentActivity.created_at.desc())
        .limit(limit)
        .all()
    )

    return {
        "total_records": len(activities),
        "history": [
            {
                "activity_id": activity.id,
                "project_id": activity.project_id,
                "description": activity.description,
                "result": activity.activity_result,
                "status": activity.status,
                "created_at": activity.created_at,
            }
            for activity in activities
        ],
    }


@router.get("/projects/summary")
def get_project_monitoring_summary(db: Session = Depends(get_db)):
    activities = (
        db.query(AgentActivity)
        .filter(
            AgentActivity.agent_name == "Monitoring Agent",
            AgentActivity.activity_type == "project_monitoring",
        )
        .order_by(AgentActivity.created_at.desc())
        .all()
    )

    latest_by_project = {}

    for activity in activities:
        if activity.project_id not in latest_by_project:
            latest_by_project[activity.project_id] = activity

    latest_results = [
        activity.activity_result or {}
        for activity in latest_by_project.values()
    ]

    severity_counts = {
        "Critical": 0,
        "High": 0,
        "Medium": 0,
        "Low": 0,
        "Normal": 0,
    }

    for result in latest_results:
        severity = result.get("overall_severity", "Normal")

        if severity in severity_counts:
            severity_counts[severity] += 1

    latest_monitoring_time = max(
        (
            activity.created_at
            for activity in latest_by_project.values()
            if activity.created_at is not None
        ),
        default=None,
    )

    return {
        "monitored_projects": len(latest_results),
        "projects_with_risks": sum(
            1 for result in latest_results
            if result.get("monitoring_status") == "Risk Detected"
        ),
        "severity_distribution": severity_counts,
        "latest_monitoring_time": latest_monitoring_time,
    }
