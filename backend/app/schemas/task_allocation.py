from pydantic import BaseModel, Field


class TaskAllocationResponse(BaseModel):
    message: str
    task_id: int
    task_title: str
    assigned_employee: dict
    assignment_id: int
    allocation_score: float
    selection_strategy: str
    score_breakdown: dict
    epsilon: float


class TaskAllocationFeedback(BaseModel):
    assignment_id: int = Field(gt=0)
    reward: float = Field(ge=0.0, le=1.0)
    outcome: str = Field(min_length=3, max_length=500)