from pydantic import BaseModel, EmailStr
from typing import Optional


class EmployeeUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    department: Optional[str] = None
    skills: Optional[str] = None
    availability: Optional[bool] = None
    current_workload: Optional[int] = None
    max_workload: Optional[int] = None
    employment_status: Optional[str] = None