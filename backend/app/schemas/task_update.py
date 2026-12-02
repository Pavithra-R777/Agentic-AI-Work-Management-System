from pydantic import BaseModel
from typing import Optional
from datetime import date, datetime


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    project_id: Optional[int] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    start_date: Optional[date] = None
    deadline: Optional[datetime] = None
    estimated_hours: Optional[int] = None
    actual_hours: Optional[int] = None