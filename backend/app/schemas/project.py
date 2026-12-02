from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import date


class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    status: Optional[str] = "Planning"
    priority: Optional[str] = "Medium"
    start_date: Optional[date] = None
    deadline: Optional[date] = None
    manager_id: Optional[int] = None


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    start_date: Optional[date] = None
    deadline: Optional[date] = None
    manager_id: Optional[int] = None
    task_count: int = 0
    completed_task_count: int = 0
    progress_percent: float = 0.0

    model_config = ConfigDict(from_attributes=True)