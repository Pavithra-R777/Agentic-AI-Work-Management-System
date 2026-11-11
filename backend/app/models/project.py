from sqlalchemy import Column, Integer, String, Text, Date, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from app.database.database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(50), default="Planning")
    priority = Column(String(20), default="Medium")
    start_date = Column(Date, nullable=True)
    deadline = Column(Date, nullable=True)
    manager_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    tasks = relationship("Task", back_populates="project")
    performance_records = relationship(
    "Performance",
    back_populates="project"
    )