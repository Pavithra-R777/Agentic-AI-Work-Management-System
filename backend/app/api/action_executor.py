from typing import Any, Dict, List

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.agents.action_executor_agent import action_executor_agent


router = APIRouter(
    prefix="/agents/action-executor",
    tags=["Action Executor"]
)


class ActionExecutorRequest(BaseModel):
    decision: str
    priority: str = "Low"
    recommended_actions: List[str] = Field(default_factory=list)


@router.post("/execute")
def execute_action(
    request: ActionExecutorRequest,
) -> Dict[str, Any]:

    decision_result = {
        "decision": request.decision,
        "priority": request.priority,
        "recommended_actions": request.recommended_actions,
    }

    result = action_executor_agent.execute(
        decision_result
    )

    return result