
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

            predicted_performance=final_performance,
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
                "rf_prediction": result["predicted_performance"],
                "rf_score": rf_score,
                "live_operational_score": live_score,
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
    Evaluate every active employee from actual work-management data.

    The application does not yet collect attendance or feedback, so those
    three model inputs remain neutral. The remaining inputs are calculated
    separately for each employee from their task history and workload.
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
                Task.status.notin_(["Cancelled", "cancelled"]),
            )
            .all()
        )

        tasks = [assignment.task for assignment in assignments]
        completed = [
            task for task in tasks
            if str(task.status).lower() == "completed"
        ]
        pending = [
            task for task in tasks
            if str(task.status).lower() != "completed"
        ]

        now = datetime.now(timezone.utc)
        on_time = 0
        late = 0
        overdue = 0

        for task in completed:
            if task.deadline:
                deadline = task.deadline
                if deadline.tzinfo is None:
                    deadline = deadline.replace(tzinfo=timezone.utc)

                completion_time = task.last_progress_at
                if completion_time is None:
                    completion_time = now

                if completion_time <= deadline:
                    on_time += 1
                else:
                    late += 1

        for task in pending:
            if task.deadline:
                deadline = task.deadline
                if deadline.tzinfo is None:
                    deadline = deadline.replace(tzinfo=timezone.utc)

                if deadline < now:
                    overdue += 1

        total_tasks = len(tasks)
        completed_count = len(completed)

        # These are deliberately calculated per employee.
        completion_rate = (
            (completed_count / total_tasks) * 100
            if total_tasks else 0.0
        )

        task_completion_timeliness = (
            (on_time / completed_count) * 100
            if completed_count else 0.0
        )

        delayed_tasks = late + overdue
        task_delays = (
            (delayed_tasks / total_tasks) * 100
            if total_tasks else 0.0
        )

        punctuality_rate = (
            max(0.0, 100.0 - task_delays)
            if total_tasks else 0.0
        )

        max_workload = max(employee.max_workload or 1, 1)
        current_workload = max(employee.current_workload or 0, 0)

        workload_balance = max(
            0.0,
            min(
                100.0,
                100.0 - (current_workload / max_workload) * 100.0,
            ),
        )

        # No attendance/feedback tables exist in the application yet.
        # Keep these as documented neutral values instead of inventing data.
        attendance_consistency = 50.0
        peer_feedback_score = 3.0
        stakeholder_feedback_sentiment = 3.0

        features = {
            "attendance_consistency": attendance_consistency,
            "task_completion_timeliness": round(
                task_completion_timeliness, 2
            ),
            "peer_feedback_score": peer_feedback_score,
            "stakeholder_feedback_sentiment":
                stakeholder_feedback_sentiment,
            "task_delays": round(task_delays, 2),
            "punctuality_rate": round(punctuality_rate, 2),
            "workload_balance": round(workload_balance, 2),
        }

        result = performance_agent.predict(features)

        # Build a live operational score from metrics that the system
        # actually observes. This prevents unavailable attendance/feedback
        # fields from dominating every employee's prediction.
        live_score = round(
            (
                completion_rate * 0.40
                + task_completion_timeliness * 0.25
                + punctuality_rate * 0.20
                + workload_balance * 0.15
            ),
            2,
        )

        # Keep Random Forest + SHAP as the ML component, but combine its
        # probability-weighted score with the live operational score.
        tier_values = {
            "Excellent": 100.0,
            "Satisfactory": 70.0,
            "Needs Improvement": 40.0,
        }

        rf_score = round(
            sum(
                tier_values.get(str(tier), 50.0) * probability
                for tier, probability
                in result["class_probabilities"].items()
            ),
            2,
        )

        performance_score = round(
            (live_score * 0.70) + (rf_score * 0.30),
            2,
        )

        if performance_score >= 80:
            final_performance = "Excellent"
        elif performance_score >= 60:
            final_performance = "Satisfactory"
        else:
            final_performance = "Needs Improvement"

        # RF probability can legitimately be identical for employees that
        # fall into the same model regions. Keep that as raw RF confidence,
        # and calculate a separate employee-specific assessment confidence
        # using the RF confidence plus the distance of the final operational
        # score from its nearest tier boundary.
        if final_performance == "Excellent":
            nearest_boundary_distance = performance_score - 80.0
        elif final_performance == "Satisfactory":
            nearest_boundary_distance = min(
                performance_score - 60.0,
                80.0 - performance_score,
            )
        else:
            nearest_boundary_distance = 60.0 - performance_score

        tier_margin = max(0.0, min(1.0, nearest_boundary_distance / 40.0))

        assessment_confidence = round(
            (
                result["prediction_confidence"] * 0.60
                + tier_margin * 0.40
            ) * 100,
            2,
        )

        record = Performance(
            employee_id=employee.id,
            project_id=None,
            tasks_completed=completed_count,
            tasks_pending=len(pending),
            average_completion_time=None,
            performance_score=performance_score,
            predicted_performance=result["predicted_performance"],
            model_explanation=json.dumps({
                "feature_contributions":
                    result["feature_contributions"],
                "top_supporting_features":
                    result["top_supporting_features"],
                "top_opposing_features":
                    result["top_opposing_features"],
                "base_value": result["base_value"],
                "explanation_limitation":
                    result["explanation_limitation"],
            }),
            performance_metrics={
                "input_features": features,
                "completion_rate": round(completion_rate, 2),
                "completed_on_time": on_time,
                "completed_late": late,
                "overdue_active_tasks": overdue,
                "current_workload": current_workload,
                "max_workload": max_workload,
                "class_probabilities":
                    result["class_probabilities"],
                "rf_prediction_confidence":
                    result["prediction_confidence"],
                "assessment_confidence": assessment_confidence,
                "model_version": result["model_version"],
                "data_source": "live_employee_task_data",
                "neutral_baseline_inputs": [
                    "attendance_consistency",
                    "peer_feedback_score",
                    "stakeholder_feedback_sentiment",
                ],
                "data_limitation":
                    result["data_limitation"],
            },
            model_version=result["model_version"],
        )

        db.add(record)
        db.flush()

        db.add(AgentActivity(
            agent_name="Random Forest Performance Agent",
            activity_type="performance_evaluation",
            description=(
                f"Performance analysis completed for "
                f"{employee.name}"
            ),
            employee_id=employee.id,
            activity_result={
                "performance_record_id": record.id,
                "predicted_performance":
                    result["predicted_performance"],
                "performance_score": performance_score,
                "live_operational_score": live_score,
                "rf_score": rf_score,
                "rf_prediction": result["predicted_performance"],
                "rf_prediction_confidence":
                    result["prediction_confidence"],
                "assessment_confidence": assessment_confidence,
                "model_version": result["model_version"],
                "input_features": features,
            },
            status="Completed",
        ))

        evaluations.append({
            "employee_id": employee.id,
            "employee_name": employee.name,
            "predicted_performance":
                final_performance,
            "rf_prediction":
                result["predicted_performance"],
            "performance_score": performance_score,
            "rf_prediction_confidence":
                result["prediction_confidence"],
            "assessment_confidence": assessment_confidence,
            "tasks_completed": completed_count,
            "tasks_pending": len(pending),
            "completion_rate": round(completion_rate, 2),
            "on_time_tasks": on_time,
            "late_tasks": late,
            "overdue_tasks": overdue,
            "current_workload": current_workload,
            "max_workload": max_workload,
            "input_features": features,
            "top_supporting_features":
                result["top_supporting_features"],
            "top_opposing_features":
                result["top_opposing_features"],
            "data_note":
                "Final performance tier combines 70% live operational performance and 30% Random Forest output. SHAP explains the Random Forest component. "
                "Attendance and feedback are neutral because those data "
                "are not yet collected.",
        })

    db.commit()

    high = sum(
        1
        for evaluation in evaluations
        if evaluation["predicted_performance"] == "Excellent"
    )

    needs_attention = sum(
        1
        for evaluation in evaluations
        if evaluation["predicted_performance"] == "Needs Improvement"
    )

    return {
        "message": "Performance analysis completed",
        "employees_evaluated": len(evaluations),
        "high_performers": high,
        "needs_attention": needs_attention,
        "model_version": performance_agent.MODEL_VERSION,
        "evaluations": evaluations,
        "data_note":
            "Final performance scores combine 70% live operational metrics "
            "with 30% Random Forest output. SHAP explains the Random Forest "
            "component. RF confidence is shown separately from the "
            "employee-specific assessment confidence. Attendance and feedback "
            "remain neutral until those data are collected.",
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
