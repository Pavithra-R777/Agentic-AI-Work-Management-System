from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import date, datetime


class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    project_id: int
    status: Optional[str] = "Pending"
    priority: Optional[str] = "Medium"
    start_date: Optional[date] = None
    deadline: Optional[date] = None
    estimated_hours: Optional[int] = None
    actual_hours: Optional[int] = 0


class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    project_id: int
    status: Optional[str] = None
    priority: Optional[str] = None
    start_date: Optional[date] = None
    deadline: Optional[date] = None
    estimated_hours: Optional[int] = None
    actual_hours: Optional[int] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)