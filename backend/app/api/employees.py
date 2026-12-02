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
# Deactivate an employee instead of physically deleting historical records
@router.delete("/{employee_id}")
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db)
):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    employee.employment_status = "Resigned"
    employee.availability = False

    active_assignments = db.query(TaskAssignment).filter(
        TaskAssignment.employee_id == employee_id,
        TaskAssignment.assignment_status.in_(["Assigned", "In Progress"])
    ).all()

    from app.agents.task_allocation_agent import EpsilonGreedyTaskAllocationAgent
    allocation_agent = EpsilonGreedyTaskAllocationAgent()

    for assignment in active_assignments:
        try:
            result = allocation_agent.allocate_task(
                db,
                assignment.task_id,
                exclude_employee_ids={employee_id},
                force_reallocation=True,
                reason_context={
                    "trigger": "employee_resigned",
                    "previous_employee_id": employee_id,
                    "reason": "Employee marked as Resigned",
                },
            )
            assignment.assignment_status = "Reallocated"
            if (employee.current_workload or 0) > 0:
                employee.current_workload -= 1
            new_id = result["assigned_employee"]["id"]
            db.add(Notification(
                employee_id=new_id,
                title="Task reassigned automatically",
                message=f"Task '{assignment.task.title}' was reassigned because {employee.name} is no longer active.",
                notification_type="Autonomous Reallocation",
                is_read=False,
            ))
        except Exception as exc:
            db.add(AgentActivity(
                agent_name="Decision Agent",
                activity_type="reallocation_failed",
                description=f"Could not reallocate task '{assignment.task.title}' after {employee.name} was marked Resigned",
                task_id=assignment.task_id,
                employee_id=employee_id,
                project_id=assignment.task.project_id,
                activity_result={"decision":"REALLOCATE_TASK","error":str(exc),"trigger":"employee_resigned"},
                status="Failed",
            ))

    db.commit()
    return {
        "message": "Employee marked as Resigned. Active tasks were reallocation-checked.",
        "employee_id": employee_id,
        "status": "Resigned",
        "tasks_checked": len(active_assignments),
    }
