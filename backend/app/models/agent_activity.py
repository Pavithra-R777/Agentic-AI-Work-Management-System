from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from app.database.database import Base
from sqlalchemy.orm import relationship


class AgentActivity(Base):
    __tablename__ = "agent_activities"

    id = Column(Integer, primary_key=True, index=True)

    agent_name = Column(String(100), nullable=False)

    activity_type = Column(String(100), nullable=False)

    description = Column(Text, nullable=True)

    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=True)

    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)

    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)

    activity_result = Column(JSON, nullable=True)

    status = Column(String(50), default="Completed")

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    task = relationship("Task")
    employee = relationship("Employee")
    project = relationship("Project")