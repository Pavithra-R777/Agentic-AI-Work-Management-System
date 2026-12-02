from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.employee import Employee
from app.models.employee_leave import EmployeeLeave
from app.schemas.employee_leave import EmployeeLeaveCreate, EmployeeLeaveResponse

router = APIRouter(prefix="/employee-leaves", tags=["Employee Availability"])


@router.post("/", response_model=EmployeeLeaveResponse)
def create_leave(payload: EmployeeLeaveCreate, db: Session = Depends(get_db)):
    if payload.end_date < payload.start_date:
        raise HTTPException(status_code=400, detail="End date cannot be before start date")

    employee = db.query(Employee).filter(Employee.id == payload.employee_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    overlap = db.query(EmployeeLeave).filter(
        EmployeeLeave.employee_id == payload.employee_id,
        EmployeeLeave.status != "Cancelled",
        EmployeeLeave.start_date <= payload.end_date,
        EmployeeLeave.end_date >= payload.start_date,
    ).first()
    if overlap:
        raise HTTPException(status_code=409, detail="This leave overlaps an existing leave period")

    leave = EmployeeLeave(**payload.model_dump())
    db.add(leave)
    db.commit()
    db.refresh(leave)
    return leave


@router.get("/", response_model=list[EmployeeLeaveResponse])
def get_leaves(db: Session = Depends(get_db)):
    return db.query(EmployeeLeave).order_by(EmployeeLeave.start_date.asc()).all()


@router.get("/employee/{employee_id}", response_model=list[EmployeeLeaveResponse])
def get_employee_leaves(employee_id: int, db: Session = Depends(get_db)):
    return (
        db.query(EmployeeLeave)
        .filter(EmployeeLeave.employee_id == employee_id)
        .order_by(EmployeeLeave.start_date.asc())
        .all()
    )


@router.delete("/{leave_id}")
def cancel_leave(leave_id: int, db: Session = Depends(get_db)):
    leave = db.query(EmployeeLeave).filter(EmployeeLeave.id == leave_id).first()
    if not leave:
        raise HTTPException(status_code=404, detail="Leave record not found")
    leave.status = "Cancelled"
    db.commit()
    return {"message": "Leave cancelled", "leave_id": leave_id}
