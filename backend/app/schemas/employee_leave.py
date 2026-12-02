from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class EmployeeLeaveCreate(BaseModel):
    employee_id: int
    start_date: date
    end_date: date
    leave_type: Optional[str] = "Leave"
    reason: Optional[str] = None


class EmployeeLeaveResponse(BaseModel):
    id: int
    employee_id: int
    start_date: date
    end_date: date
    leave_type: Optional[str] = None
    reason: Optional[str] = None
    status: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
