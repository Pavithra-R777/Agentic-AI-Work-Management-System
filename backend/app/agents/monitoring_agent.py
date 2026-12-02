
from datetime import date, datetime, time
from typing import Any

import numpy as np
from sklearn.ensemble import IsolationForest
from sqlalchemy.orm import Session

from app.models.task import Task
from app.models.project import Project
from app.models.employee import Employee
from app.models.task_assignment import TaskAssignment
from app.models.agent_activity import AgentActivity
from app.agents.time_awareness import TimeAwareness


class MonitoringAgent:
    FEATURE_NAMES = [
        "Estimated Hours",
        "Actual Hours",
        "Actual-to-Estimated Hours Ratio",
        "Overdue Days",
        "Task Priority",
        "Employee Workload Ratio",
        "Days Until Deadline",
        "Project Priority",
        "Employee Assignment Status",
    ]

    PRIORITY_MAPPING = {
        "low": 1,
        "medium": 2,
        "high": 3,
        "critical": 4,
    }

    SEVERITY_ORDER = {
        "Critical": 4,
        "High": 3,
        "Medium": 2,
        "Low": 1,
    }

    def __init__(
        self,
        contamination: float = 0.10,
        random_state: int = 42,
        project_deadline_warning_days: int = 3,
    ):
        self.contamination = contamination
        self.random_state = random_state
        self.project_deadline_warning_days = project_deadline_warning_days

    # --------------------------------------------------
    # DATE AND STATUS HELPERS
    # --------------------------------------------------

    @staticmethod
    def _normalise_status(status: str | None) -> str:
        return (status or "").strip().lower().replace("_", " ")

    @staticmethod
    def _as_date(value: Any) -> date | None:
        if value is None:
            return None

        if isinstance(value, date) and not hasattr(value, "hour"):
            return value

        if hasattr(value, "date"):
            return value.date()

        return value

    # --------------------------------------------------
    # FEATURE ENGINEERING
    # --------------------------------------------------

    @classmethod
    def extract_task_features(
        cls,
        task: Task,
        project: Project,
        employee: Employee | None,
    ) -> list[float]:

        now = datetime.now()

        estimated_hours = float(task.estimated_hours or 0)
        actual_hours = float(task.actual_hours or 0)

        hours_ratio = (
            actual_hours / estimated_hours
            if estimated_hours > 0
            else 0.0
        )

        task_deadline = task.deadline
        task_status = cls._normalise_status(task.status)

        if task_deadline and not isinstance(task_deadline, datetime):
            task_deadline = datetime.combine(task_deadline, time.max)

        overdue_hours = (
            max(0.0, (now - task_deadline).total_seconds() / 3600.0)
            if task_deadline and task_status != "completed"
            else 0.0
        )

        priority_score = cls.PRIORITY_MAPPING.get(
            cls._normalise_status(task.priority),
            2,
        )

        workload_ratio = 0.0

        if employee and employee.max_workload:
            workload_ratio = (
                float(employee.current_workload or 0)
                / float(employee.max_workload)
            )

        days_until_deadline = (
            (task_deadline - now).total_seconds() / 86400.0
            if task_deadline
            else 30.0
        )

        project_priority = cls.PRIORITY_MAPPING.get(
            cls._normalise_status(project.priority),
            2,
        )

        is_assigned = 1.0 if employee else 0.0

        return [
            estimated_hours,
            actual_hours,
            hours_ratio,
            float(overdue_hours / 24.0),
            float(priority_score),
            float(workload_ratio),
            float(days_until_deadline),
            float(project_priority),
            is_assigned,
        ]

    # --------------------------------------------------
    # THRESHOLD-BASED TASK RISK DETECTION
    # --------------------------------------------------

    @classmethod
    def detect_threshold_risks(
        cls,
        task: Task,
        employee: Employee | None,
    ) -> list[dict[str, Any]]:

        risks = []
        now = datetime.now()

        task_status = cls._normalise_status(task.status)
        task_deadline = task.deadline
        if task_deadline and not isinstance(task_deadline, datetime):
            task_deadline = datetime.combine(task_deadline, time.max)

        # Rule 1: An active task must have an employee.
        if task_status == "in progress" and employee is None:
            risks.append({
                "risk_type": "Unassigned Active Task",
                "severity": "High",
                "description": (
                    "The task is marked In Progress but has no active "
                    "employee assignment."
                ),
            })

        # Rule 2: Exact deadline detection.
        if task_deadline and task_status not in ("completed", "cancelled"):
            seconds_remaining = (task_deadline - now).total_seconds()
            if seconds_remaining < 0:
                overdue_hours = abs(seconds_remaining) / 3600.0
                risks.append({
                    "risk_type": "Overdue Task",
                    "severity": "Critical",
                    "description": f"Task is overdue by {overdue_hours:.1f} hour(s).",
                })
            else:
                hours_remaining = seconds_remaining / 3600.0
                progress = float(task.progress_percent or 0)
                estimated = float(task.estimated_hours or 0)
                actual = float(task.actual_hours or 0)
                remaining_hours = max(0.0, estimated - actual)
                if progress > 0 and estimated > 0:
                    remaining_hours = min(remaining_hours, estimated * (1 - progress / 100.0))
                if hours_remaining <= 2:
                    risks.append({
                        "risk_type": "Deadline Imminent",
                        "severity": "Critical" if remaining_hours > hours_remaining else "High",
                        "description": f"Only {hours_remaining:.1f} hour(s) remain before the deadline.",
                    })
                elif hours_remaining <= 8 and progress < 70:
                    risks.append({
                        "risk_type": "Deadline Approaching",
                        "severity": "High",
                        "description": f"Deadline is in {hours_remaining:.1f} hour(s) and progress is {progress:.0f}%.",
                    })

        # Rule 3: Excessive time consumption.
        estimated = float(task.estimated_hours or 0)
        actual = float(task.actual_hours or 0)

        if estimated > 0 and actual > estimated * 1.5:
            risks.append({
                "risk_type": "Excessive Time Consumption",
                "severity": "High",
                "description": (
                    f"Actual hours ({actual}) exceed 150% of "
                    f"estimated hours ({estimated})."
                ),
            })

        # Rule 4: Employee workload.
        if employee and employee.max_workload:
            workload = float(employee.current_workload or 0)
            capacity = float(employee.max_workload)
            ratio = workload / capacity

            if ratio >= 1:
                risks.append({
                    "risk_type": "Workload Exceeded",
                    "severity": "Critical",
                    "description": (
                        f"Employee {employee.name} has reached or "
                        "exceeded maximum workload capacity."
                    ),
                })

            elif ratio >= 0.9:
                risks.append({
                    "risk_type": "High Employee Workload",
                    "severity": "High",
                    "description": (
                        f"Employee {employee.name} is using "
                        f"{ratio * 100:.1f}% of workload capacity."
                    ),
                })

        return risks

    # --------------------------------------------------
    # ISOLATION FOREST EXPLANATIONS
    # --------------------------------------------------

    def explain_anomaly(
        self,
        feature_row: np.ndarray,
        feature_matrix: np.ndarray,
    ) -> dict[str, Any]:
        """
        Provides an approximate feature-deviation explanation.

        This is a diagnostic comparison against the monitored task
        population. It is not a native Isolation Forest explanation
        or a formal SHAP explanation.
        """

        median_values = np.median(feature_matrix, axis=0)
        mad_values = np.median(
            np.abs(feature_matrix - median_values),
            axis=0,
        )

        standard_deviations = np.std(feature_matrix, axis=0)

        # Use standard deviation where MAD is zero.
        scales = np.where(
            mad_values > 0,
            mad_values * 1.4826,
            standard_deviations,
        )

        # Avoid division by zero for constant features.
        scales = np.where(scales > 0, scales, 1.0)

        deviations = np.abs(feature_row - median_values) / scales

        ranked_indices = np.argsort(deviations)[::-1][:3]

        contributing_features = []

        for index in ranked_indices:
            if deviations[index] <= 0:
                continue

            contributing_features.append({
                "feature": self.FEATURE_NAMES[index],
                "observed_value": round(float(feature_row[index]), 3),
                "population_median": round(
                    float(median_values[index]), 3
                ),
                "deviation_score": round(
                    float(deviations[index]), 3
                ),
            })

        if contributing_features:
            explanation = (
                "The most unusual feature values compared with the "
                "monitored task population are listed in the "
                "feature-deviation explanation."
            )
        else:
            explanation = (
                "The model detected an unusual combination of features, "
                "but no individual feature showed a strong deviation."
            )

        return {
            "method": "Robust median-deviation diagnostic",
            "explanation": explanation,
            "contributing_features": contributing_features,
        }

    # --------------------------------------------------
    # ISOLATION FOREST DETECTION
    # --------------------------------------------------

    def detect_anomalies(
        self,
        feature_matrix: np.ndarray,
    ) -> list[dict[str, Any]]:

        sample_count = len(feature_matrix)

        if sample_count < 5:
            return [
                {
                    "anomaly_detected": None,
                    "anomaly_score": None,
                    "detection_status": "Insufficient data",
                    "explanation": (
                        "Isolation Forest requires at least 5 task "
                        "records for this monitoring run."
                    ),
                    "feature_explanation": None,
                }
                for _ in range(sample_count)
            ]

        model = IsolationForest(
            n_estimators=200,
            contamination=self.contamination,
            random_state=self.random_state,
        )

        predictions = model.fit_predict(feature_matrix)
        scores = model.decision_function(feature_matrix)

        results = []

        for index, (prediction, score) in enumerate(
            zip(predictions, scores)
        ):
            is_anomaly = prediction == -1

            feature_explanation = (
                self.explain_anomaly(
                    feature_matrix[index],
                    feature_matrix,
                )
                if is_anomaly
                else None
            )

            results.append({
                "anomaly_detected": bool(is_anomaly),
                "anomaly_score": round(float(score), 6),
                "detection_status": (
                    "Anomaly" if is_anomaly else "Normal"
                ),
                "explanation": (
                    feature_explanation["explanation"]
                    if is_anomaly
                    else "No statistical anomaly detected."
                ),
                "feature_explanation": feature_explanation,
            })

        return results

    # --------------------------------------------------
    # MAIN TASK MONITORING PROCESS
    # --------------------------------------------------

    def monitor_tasks(self, db: Session) -> dict[str, Any]:

        tasks = db.query(Task).all()

        if not tasks:
            return {
                "message": "No tasks available for monitoring.",
                "total_tasks": 0,
                "tasks_with_risks": 0,
                "statistical_anomalies": 0,
                "isolation_forest_status": "No data",
                "results": [],
            }

        feature_rows = []
        task_records = []

        for task in tasks:
            project = (
                db.query(Project)
                .filter(Project.id == task.project_id)
                .first()
            )

            if not project:
                continue

            assignment = (
                db.query(TaskAssignment)
                .filter(
                    TaskAssignment.task_id == task.id,
                    TaskAssignment.assignment_status.in_(
                        ["Assigned", "In Progress"]
                    ),
                )
                .first()
            )

            employee = None

            if assignment:
                employee = (
                    db.query(Employee)
                    .filter(
                        Employee.id == assignment.employee_id
                    )
                    .first()
                )

            features = self.extract_task_features(
                task,
                project,
                employee,
            )

            feature_rows.append(features)

            task_records.append({
                "task": task,
                "project": project,
                "employee": employee,
            })

        if not task_records:
            return {
                "message": "No valid task records found.",
                "total_tasks": 0,
                "tasks_with_risks": 0,
                "statistical_anomalies": 0,
                "isolation_forest_status": "No data",
                "results": [],
            }

        feature_matrix = np.asarray(feature_rows, dtype=float)

        isolation_results = self.detect_anomalies(feature_matrix)

        monitoring_results = []

        for index, record in enumerate(task_records):
            task = record["task"]
            project = record["project"]
            employee = record["employee"]

            threshold_risks = self.detect_threshold_risks(
                task,
                employee,
            )

            isolation_result = isolation_results[index]
            detected_risks = list(threshold_risks)

            if isolation_result["anomaly_detected"] is True:
                detected_risks.append({
                    "risk_type": "Statistical Anomaly",
                    "severity": "Medium",
                    "description": isolation_result["explanation"],
                })

            overall_severity = max(
                (
                    self.SEVERITY_ORDER.get(risk["severity"], 1)
                    for risk in detected_risks
                ),
                default=0,
            )

            severity_name = {
                4: "Critical",
                3: "High",
                2: "Medium",
                1: "Low",
                0: "Normal",
            }[overall_severity]

            result = {
                "task_id": task.id,
                "task_title": task.title,
                "project_id": project.id,
                "project_name": project.name,
                "employee_id": employee.id if employee else None,
                "employee_name": employee.name if employee else None,
                "task_status": task.status,
                "isolation_forest": isolation_result,
                "threshold_risks": threshold_risks,
                "detected_risks": detected_risks,
                "overall_severity": severity_name,
                "monitoring_status": (
                    "Risk Detected" if detected_risks else "Normal"
                ),
            }

            monitoring_results.append(result)

            db.add(
                AgentActivity(
                    agent_name="Monitoring Agent",
                    activity_type="task_monitoring",
                    description=(
                        f"Monitoring completed for task '{task.title}'. "
                        f"Result: {severity_name}"
                    ),
                    task_id=task.id,
                    employee_id=employee.id if employee else None,
                    project_id=project.id,
                    activity_result=result,
                    status="Completed",
                )
            )

        db.commit()

        risk_count = sum(
            1 for result in monitoring_results
            if result["monitoring_status"] == "Risk Detected"
        )

        anomaly_count = sum(
            1 for result in monitoring_results
            if result["isolation_forest"]["anomaly_detected"] is True
        )

        return {
            "message": "Task monitoring completed successfully.",
            "total_tasks": len(monitoring_results),
            "tasks_with_risks": risk_count,
            "statistical_anomalies": anomaly_count,
            "isolation_forest_status": (
                "Active"
                if len(monitoring_results) >= 5
                else "Insufficient data"
            ),
            "results": monitoring_results,
        }

    # --------------------------------------------------
    # PROJECT DEADLINE MONITORING
    # --------------------------------------------------

    def monitor_projects(self, db: Session) -> dict[str, Any]:

        projects = db.query(Project).all()
        today = date.today()
        project_results = []

        for project in projects:
            project_status = self._normalise_status(project.status)

            project_tasks = (
                db.query(Task)
                .filter(Task.project_id == project.id)
                .all()
            )

            total_tasks = len(project_tasks)

            completed_tasks = sum(
                1 for task in project_tasks
                if self._normalise_status(task.status) == "completed"
            )

            progress_percentage = (
                round((completed_tasks / total_tasks) * 100, 2)
                if total_tasks > 0
                else 0.0
            )

            project_deadline = self._as_date(project.deadline)
            risks = []
            days_remaining = None

            if project_deadline:
                days_remaining = (project_deadline - today).days

            if project_status not in ["completed", "cancelled"]:
                if days_remaining is not None and days_remaining < 0:
                    overdue_days = abs(days_remaining)

                    risks.append({
                        "risk_type": "Overdue Project",
                        "severity": (
                            "Critical" if overdue_days > 7 else "High"
                        ),
                        "description": (
                            f"Project deadline was exceeded by "
                            f"{overdue_days} days."
                        ),
                    })

                elif (
                    days_remaining is not None
                    and days_remaining
                    <= self.project_deadline_warning_days
                ):
                    risks.append({
                        "risk_type": "Project Deadline Approaching",
                        "severity": "Medium",
                        "description": (
                            f"Project deadline is in {days_remaining} "
                            "days. Review remaining work."
                        ),
                    })

            severity_value = max(
                (
                    self.SEVERITY_ORDER.get(risk["severity"], 1)
                    for risk in risks
                ),
                default=0,
            )

            severity_name = {
                4: "Critical",
                3: "High",
                2: "Medium",
                1: "Low",
                0: "Normal",
            }[severity_value]

            result = {
                "project_id": project.id,
                "project_name": project.name,
                "project_status": project.status,
                "deadline": (
                    project_deadline.isoformat()
                    if project_deadline else None
                ),
                "days_remaining": days_remaining,
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "progress_percentage": progress_percentage,
                "detected_risks": risks,
                "overall_severity": severity_name,
                "monitoring_status": (
                    "Risk Detected" if risks else "Normal"
                ),
            }

            project_results.append(result)

            db.add(
                AgentActivity(
                    agent_name="Monitoring Agent",
                    activity_type="project_monitoring",
                    description=(
                        f"Monitoring completed for project "
                        f"'{project.name}'. Result: {severity_name}"
                    ),
                    project_id=project.id,
                    activity_result=result,
                    status="Completed",
                )
            )

        db.commit()

        return {
            "message": "Project monitoring completed successfully.",
            "total_projects": len(project_results),
            "projects_with_risks": sum(
                1 for result in project_results
                if result["monitoring_status"] == "Risk Detected"
            ),
            "results": project_results,
        }


monitoring_agent = MonitoringAgent(
    contamination=0.10,
    random_state=42,
    project_deadline_warning_days=3,
)
