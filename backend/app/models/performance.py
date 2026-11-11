from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.database import Base


class Performance(Base):
    __tablename__ = "performance"

    id = Column(Integer, primary_key=True, index=True)

    employee_id = Column(
        Integer,
        ForeignKey("employees.id"),
        nullable=False
    )

    project_id = Column(
        Integer,
        ForeignKey("projects.id"),
        nullable=True
    )

    tasks_completed = Column(Integer, default=0)

    tasks_pending = Column(Integer, default=0)

    average_completion_time = Column(Float, nullable=True)

    performance_score = Column(Float, nullable=True)

    predicted_performance = Column(String(50), nullable=True)

    model_explanation = Column(Text, nullable=True)

    performance_metrics = Column(JSON, nullable=True)

    model_version = Column(String(100), nullable=True)

    evaluated_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    employee = relationship(
    "Employee",
    back_populates="performance_records"
    )

    project = relationship(
        "Project",
        back_populates="performance_records"
    )