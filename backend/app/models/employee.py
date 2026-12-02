from sqlalchemy import Column, Integer, String, Boolean, DateTime, func
from sqlalchemy.orm import relationship
from app.database.database import Base


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    department = Column(String(100), nullable=True)
    skills = Column(String(500), nullable=True)
    availability = Column(Boolean, default=True)
    employment_status = Column(String(30), default="Active")
    current_workload = Column(Integer, default=0)
    max_workload = Column(Integer, default=5)
    created_at = Column(DateTime, server_default=func.now())
    task_assignments = relationship(
    "TaskAssignment",
    back_populates="employee"
    )

    performance_records = relationship(
        "Performance",
        back_populates="employee"
    )

    notifications = relationship(
        "Notification",
        back_populates="employee"
    )