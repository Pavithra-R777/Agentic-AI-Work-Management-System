from sqlalchemy import Column, Integer, Date, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database.database import Base


class EmployeeLeave(Base):
    __tablename__ = "employee_leaves"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False, index=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    leave_type = Column(String(50), default="Leave")
    reason = Column(String(500), nullable=True)
    status = Column(String(30), default="Planned")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    employee = relationship("Employee")
