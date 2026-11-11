from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.agents.progress_monitoring_agent import ProgressMonitoringAgent


router = APIRouter(
    prefix="/agents/progress-monitoring",
    tags=["Progress Monitoring Agent"]
)


@router.post("/run/{project_id}")
def run_progress_monitoring(
    project_id: int,
    db: Session = Depends(get_db)
):
    """
    Run the Progress Monitoring Agent for a project.
    """

    agent = ProgressMonitoringAgent(db)

    try:
        result = agent.monitor_project(project_id)
        return result

    except ValueError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Progress monitoring failed: {str(e)}"
        )