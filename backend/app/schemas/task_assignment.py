from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TaskAssignmentCreate(BaseModel):
    task_id: int = Field(gt=0)
    employee_id: int = Field(gt=0)
    assignment_status: str = "Assigned"
    allocation_score: Optional[float] = None


class TaskAssignmentUpdate(BaseModel):
    task_id: int = Field(gt=0)
    employee_id: int = Field(gt=0)
    assignment_status: Optional[str] = None
    allocation_score: Optional[float] = None


class TaskAssignmentResponse(BaseModel):
    id: int
    task_id: int
    employee_id: int
    assigned_at: Optional[datetime] = None
    assignment_status: Optional[str] = None
    allocation_score: Optional[float] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)