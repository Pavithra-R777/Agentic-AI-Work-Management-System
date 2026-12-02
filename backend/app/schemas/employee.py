from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional


class EmployeeCreate(BaseModel):
    name: str
    email: EmailStr
    department: Optional[str] = None
    skills: Optional[str] = None
    availability: Optional[bool] = True
    current_workload: Optional[int] = 0
    max_workload: Optional[int] = 40
    employment_status: Optional[str] = "Active"


class EmployeeResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    department: Optional[str] = None
    skills: Optional[str] = None
    availability: Optional[bool] = None
    current_workload: Optional[int] = None
    max_workload: Optional[int] = None
    employment_status: Optional[str] = "Active"

    model_config = ConfigDict(from_attributes=True)