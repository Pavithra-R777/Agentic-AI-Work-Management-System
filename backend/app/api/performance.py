
import json

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.agents.performance_agent import performance_agent

from app.models.employee import Employee
from app.models.project import Project
from app.models.performance import Performance
from app.models.agent_activity import AgentActivity
from app.models.task import Task
from app.models.task_assignment import TaskAssignment
from datetime import datetime, timezone

from app.schemas.performance import PerformancePredictionRequest


router = APIRouter(
    prefix="/agents/performance",
    tags=["Performance Agent"],
)


@router.post("/evaluate")
def evaluate_employee_performance(
    request: PerformancePredictionRequest,
    db: Session = Depends(get_db),
):
    employee = (
        db.query(Employee)
        .filter(Employee.id == request.employee_id)
        .first()
    )

    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found",
        )

    if request.project_id is not None:
        project = (
            db.query(Project)
            .filter(Project.id == request.project_id)
            .first()
        )

        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found",
            )

    try:
        features = request.get_features()

        result = performance_agent.predict(features)

        explanation_json = json.dumps(
            {
                "feature_contributions":
                    result["feature_contributions"],
                "top_supporting_features":
                    result["top_supporting_features"],
                "top_opposing_features":
                    result["top_opposing_features"],
                "base_value": result["base_value"],
                "explanation_limitation":
                    result["explanation_limitation"],
            }
        )

        metrics = {
            "input_features": features,
            "class_probabilities": result["class_probabilities"],
            "prediction_confidence":
                result["prediction_confidence"],
            "model_version": result["model_version"],
            "data_limitation": result["data_limitation"],
            "explanation_limitation":
                result["explanation_limitation"],
        }

        performance_record = Performance(
            employee_id=request.employee_id,
            project_id=request.project_id,

            # These fields are not model input features.
            tasks_completed=0,
            tasks_pending=0,
            average_completion_time=None,

            # Do not confuse classification confidence with a
            # verified employee performance score.
            performance_score=None,

            predicted_performance=result["predicted_performance"],
            model_explanation=explanation_json,
            performance_metrics=metrics,
            model_version=result["model_version"],
        )

        db.add(performance_record)
        db.flush()

        activity = AgentActivity(
            agent_name="Random Forest Performance Agent",
            activity_type="performance_evaluation",
            description=(
                f"Performance classification generated for "
                f"employee {employee.id} ({employee.name})"
            ),
            employee_id=employee.id,
            project_id=request.project_id,
            activity_result={
                "performance_record_id": performance_record.id,
                "predicted_performance":
                    result["predicted_performance"],
                "prediction_confidence":
                    result["prediction_confidence"],
                "model_version": result["model_version"],
            },
            status="Completed",
        )

        db.add(activity)
        db.commit()
        db.refresh(performance_record)

        return {
            "message": "Performance evaluation completed successfully",
            "record_id": performance_record.id,
            "employee_id": employee.id,
            "employee_name": employee.name,
            "project_id": request.project_id,
            "evaluation": result,
            "evaluated_at": performance_record.evaluated_at,
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Performance evaluation failed: {str(error)}",
        )

@router.post("/run")
def run_performance_analysis(db: Session = Depends(get_db)):
    """
    Evaluate all active employees using current task/assignment data.
    Features that are not yet collected by the application use neutral
    baseline values and are explicitly marked as unavailable.
    """
    employees = (
        db.query(Employee)
        .filter(Employee.employment_status == "Active")
        .all()
    )

    evaluations = []
    for employee in employees:
        assignments = (
            db.query(TaskAssignment)
            .join(Task, Task.id == TaskAssignment.task_id)
            .filter(
                TaskAssignment.employee_id == employee.id,
                TaskAssignment.assignment_status == "Assigned",
                Task.status.notin_(["Cancelled", "cancelled"]),
            )
            .all()
        )

        tasks = [a.task for a in assignments]
        completed = [t for t in tasks if str(t.status).lower() == "completed"]
        now = datetime.now(timezone.utc)

        on_time = 0
        late = 0
        for task in completed:
            if task.deadline:
                deadline = task.deadline
                if deadline.tzinfo is None:
                    deadline = deadline.replace(tzinfo=timezone.utc)
                if (task.last_progress_at or now) <= deadline:
                    on_time += 1
                else:
                    late += 1

        overdue_active = 0
        for task in tasks:
            if str(task.status).lower() != "completed" and task.deadline:
                deadline = task.deadline
                if deadline.tzinfo is None:
                    deadline = deadline.replace(tzinfo=timezone.utc)
                if deadline < now:
                    overdue_active += 1

        completion_timeliness = round((on_time / len(completed)) * 100, 2) if completed else 50.0
        task_delays = round(((late + overdue_active) / max(len(tasks), 1)) * 100, 2)
        punctuality_rate = round(max(0.0, 100.0 - task_delays), 2)

        max_workload = max(employee.max_workload or 1, 1)
        workload_balance = round(
            max(0.0, min(100.0, 100.0 - ((employee.current_workload or 0) / max_workload) * 100.0)),
            2,
        )

        features = {
            "attendance_consistency": 50.0,
            "task_completion_timeliness": completion_timeliness,
            "peer_feedback_score": 3.0,
            "stakeholder_feedback_sentiment": 3.0,
            "task_delays": task_delays,
            "punctuality_rate": punctuality_rate,
            "workload_balance": workload_balance,
        }

        result = performance_agent.predict(features)

        record = Performance(
            employee_id=employee.id,
            tasks_completed=len(completed),
            tasks_pending=max(0, len(tasks) - len(completed)),
            average_completion_time=None,
            performance_score=None,
            predicted_performance=result["predicted_performance"],
            model_explanation=json.dumps({
                "feature_contributions": result["feature_contributions"],
                "top_supporting_features": result["top_supporting_features"],
                "top_opposing_features": result["top_opposing_features"],
                "base_value": result["base_value"],
                "explanation_limitation": result["explanation_limitation"],
            }),
            performance_metrics={
                "input_features": features,
                "source": "current_task_assignment_data",
                "unavailable_inputs": [
                    "attendance_consistency",
                    "peer_feedback_score",
                    "stakeholder_feedback_sentiment",
                ],
                "class_probabilities": result["class_probabilities"],
                "prediction_confidence": result["prediction_confidence"],
                "model_version": result["model_version"],
                "data_limitation": result["data_limitation"],
            },
            model_version=result["model_version"],
        )
        db.add(record)
        db.flush()

        db.add(AgentActivity(
            agent_name="Random Forest Performance Agent",
            activity_type="performance_evaluation",
            description=f"Performance analysis completed for {employee.name}",
            employee_id=employee.id,
            activity_result={
                "performance_record_id": record.id,
                "predicted_performance": result["predicted_performance"],
                "prediction_confidence": result["prediction_confidence"],
                "model_version": result["model_version"],
                "input_features": features,
            },
            status="Completed",
        ))

        evaluations.append({
            "employee_id": employee.id,
            "employee_name": employee.name,
            "predicted_performance": result["predicted_performance"],
            "prediction_confidence": result["prediction_confidence"],
            "top_supporting_features": result["top_supporting_features"],
            "top_opposing_features": result["top_opposing_features"],
            "tasks_completed": len(completed),
            "tasks_pending": max(0, len(tasks) - len(completed)),
            "data_note": "Attendance and feedback inputs are currently neutral baseline values because the system does not yet collect those fields.",
        })

    db.commit()

    high = sum(
        1 for e in evaluations
        if any(x in e["predicted_performance"].lower() for x in ["high", "excellent"])
    )
    needs_attention = sum(
        1 for e in evaluations
        if any(x in e["predicted_performance"].lower() for x in ["low", "poor", "risk", "attention"])
    )

    return {
        "message": "Performance analysis completed",
        "employees_evaluated": len(evaluations),
        "high_performers": high,
        "needs_attention": needs_attention,
        "model_version": performance_agent.MODEL_VERSION,
        "evaluations": evaluations,
        "data_note": "The Random Forest was trained on synthetic data. Current task metrics are used where available; attendance and feedback are neutral baselines until those data are collected.",
    }



@router.get("/history/{employee_id}")
def get_employee_performance_history(
    employee_id: int,
    limit: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    employee = (
        db.query(Employee)
        .filter(Employee.id == employee_id)
        .first()
    )

    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found",
        )

    records = (
        db.query(Performance)
        .filter(Performance.employee_id == employee_id)
        .order_by(Performance.evaluated_at.desc())
        .limit(limit)
        .all()
    )

    return {
        "employee_id": employee.id,
        "employee_name": employee.name,
        "total_records": len(records),
        "history": [
            {
                "record_id": record.id,
                "project_id": record.project_id,
                "predicted_performance":
                    record.predicted_performance,
                "model_version": record.model_version,
                "evaluated_at": record.evaluated_at,
                "performance_metrics":
                    record.performance_metrics,
                "model_explanation":
                    record.model_explanation,
            }
            for record in records
        ],
    }


@router.get("/model-status")
def get_performance_model_status():
    try:
        return performance_agent.get_model_status()

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve performance model status",
        )
