from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.agent_activity import AgentActivity


router = APIRouter(
    prefix="/agent-activities",
    tags=["Agent Activities"],
)


@router.get("/")
def get_agent_activities(
    db: Session = Depends(get_db),
):
    activities = (
        db.query(AgentActivity)
        .order_by(AgentActivity.created_at.desc())
        .all()
    )

    return [
        {
            "id": activity.id,
            "agent_name": activity.agent_name,
            "activity_type": activity.activity_type,
            "description": activity.description,
            "task_id": activity.task_id,
            "employee_id": activity.employee_id,
            "project_id": activity.project_id,
            "activity_result": activity.activity_result,
            "status": activity.status,
            "created_at": activity.created_at,
        }
        for activity in activities
    ]