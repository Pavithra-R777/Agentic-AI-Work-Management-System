from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.agents.langgraph_agent import LangGraphAgent


router = APIRouter(
    prefix="/agents/langgraph",
    tags=["LangGraph"]
)


class LangGraphRequest(BaseModel):
    query: str

    document_id: Optional[int] = None
    top_k: int = 5

    task_id: Optional[int] = None
    project_id: Optional[int] = None
    employee_id: Optional[int] = None

    attendance_consistency: Optional[float] = None
    task_completion_timeliness: Optional[float] = None
    peer_feedback_score: Optional[float] = None
    stakeholder_feedback_sentiment: Optional[float] = None
    task_delays: Optional[float] = None
    punctuality_rate: Optional[float] = None
    workload_balance: Optional[float] = None


@router.post("/run")
def run_langgraph(
    request: LangGraphRequest,
    db: Session = Depends(get_db)
):

    agent = LangGraphAgent(db)

    result = agent.run(
        query=request.query,

        document_id=request.document_id,
        top_k=request.top_k,

        task_id=request.task_id,
        project_id=request.project_id,
        employee_id=request.employee_id,

        attendance_consistency=request.attendance_consistency,
        task_completion_timeliness=request.task_completion_timeliness,
        peer_feedback_score=request.peer_feedback_score,
        stakeholder_feedback_sentiment=request.stakeholder_feedback_sentiment,
        task_delays=request.task_delays,
        punctuality_rate=request.punctuality_rate,
        workload_balance=request.workload_balance
    )

    return {
        "query": request.query,

        "action": result.get("action"),

        "actions": result.get(
            "actions",
            []
        ),

        "mode": result.get(
            "mode"
        ),

        "model": result.get(
            "model"
        ),

        "agent_results": result.get(
            "agent_results",
            {}
        ),

        "decision_result": result.get(
            "decision_result",
            {}
        ),

        "action_execution_result": result.get(
            "action_execution_result",
            {}
        ),        

        "response": result.get(
            "response",
            ""
        )
    }