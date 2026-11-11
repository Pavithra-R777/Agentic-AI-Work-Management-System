from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.employee import Employee
from app.schemas.employee import EmployeeCreate, EmployeeResponse
from app.schemas.employee_update import EmployeeUpdate

from app.models.task_assignment import TaskAssignment
from app.models.performance import Performance
from app.models.notification import Notification
from app.models.agent_activity import AgentActivity
from app.models.project import Project
router = APIRouter(
    prefix="/employees",
    tags=["Employees"]
)


# Add a new employee
@router.post("/", response_model=EmployeeResponse)
def create_employee(
    employee: EmployeeCreate,
    db: Session = Depends(get_db)
):
    existing_employee = db.query(Employee).filter(
        Employee.email == employee.email
    ).first()

    if existing_employee:
        raise HTTPException(
            status_code=400,
            detail="Employee with this email already exists"
        )

    new_employee = Employee(**employee.model_dump())

    db.add(new_employee)
    db.commit()
    db.refresh(new_employee)

    return new_employee


# Retrieve all employees
@router.get("/", response_model=list[EmployeeResponse])
def get_employees(db: Session = Depends(get_db)):
    employees = db.query(Employee).all()
    return employees


# Retrieve one employee using ID
@router.get("/{employee_id}", response_model=EmployeeResponse)
def get_employee(
    employee_id: int,
    db: Session = Depends(get_db)
):
    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    return employee
# Update an employee
@router.put("/{employee_id}", response_model=EmployeeResponse)
def update_employee(
    employee_id: int,
    employee_data: EmployeeUpdate,
    db: Session = Depends(get_db)
):
    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    update_data = employee_data.model_dump(exclude_unset=True)

    if "email" in update_data:
        existing_email = db.query(Employee).filter(
            Employee.email == update_data["email"],
            Employee.id != employee_id
        ).first()

        if existing_email:
            raise HTTPException(
                status_code=400,
                detail="Email already belongs to another employee"
            )

    for key, value in update_data.items():
        setattr(employee, key, value)

    db.commit()
    db.refresh(employee)

    return employee
# Delete an employee
@router.delete("/{employee_id}")
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db)
):
    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    related_records = [
        db.query(TaskAssignment).filter(
            TaskAssignment.employee_id == employee_id
        ).first(),

        db.query(Performance).filter(
            Performance.employee_id == employee_id
        ).first(),

        db.query(Notification).filter(
            Notification.employee_id == employee_id
        ).first(),

        db.query(AgentActivity).filter(
            AgentActivity.employee_id == employee_id
        ).first()
    ]

    if any(related_records):
        raise HTTPException(
            status_code=409,
            detail="Cannot delete employee because related records exist"
        )
    managed_project = db.query(Project).filter(
    Project.manager_id == employee_id
    ).first()

    if managed_project:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete employee because they manage a project"
        )
    db.delete(employee)
    db.commit()

    return {
        "message": "Employee deleted successfully",
        "employee_id": employee_id
    }