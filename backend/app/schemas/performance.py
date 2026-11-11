
from pydantic import BaseModel, Field


class PerformancePredictionRequest(BaseModel):
    employee_id: int = Field(gt=0)
    project_id: int | None = Field(default=None, gt=0)

    attendance_consistency: float = Field(ge=0, le=100)
    task_completion_timeliness: float = Field(ge=0, le=100)

    peer_feedback_score: float = Field(ge=1, le=5)
    stakeholder_feedback_sentiment: float = Field(ge=1, le=5)

    task_delays: float = Field(ge=0, le=100)
    punctuality_rate: float = Field(ge=0, le=100)
    workload_balance: float = Field(ge=0, le=100)

    def get_features(self):
        return {
            "attendance_consistency": self.attendance_consistency,
            "task_completion_timeliness": self.task_completion_timeliness,
            "peer_feedback_score": self.peer_feedback_score,
            "stakeholder_feedback_sentiment":
                self.stakeholder_feedback_sentiment,
            "task_delays": self.task_delays,
            "punctuality_rate": self.punctuality_rate,
            "workload_balance": self.workload_balance,
        }
