from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.agents.time_awareness import TimeAwareness
from app.agents.task_allocation_agent import EpsilonGreedyTaskAllocationAgent
from app.models.task import Task
from app.models.task_assignment import TaskAssignment
from app.models.notification import Notification
from app.models.agent_activity import AgentActivity


class AutonomousMonitorAgent:
    """Continuously observes deadlines, progress proxies, leave and workload, then acts."""

    def __init__(self, db: Session):
        self.db = db
        self.allocation_agent = EpsilonGreedyTaskAllocationAgent()

    def _notify(self, employee_id, title, message, notification_type):
        self.db.add(Notification(
            employee_id=employee_id,
            title=title,
            message=message,
            notification_type=notification_type,
            is_read=False,
        ))

    def run_cycle(self) -> dict:
        now = datetime.now()
        tasks = (
            self.db.query(Task)
            .filter(Task.status.notin_(
                ["Completed", "completed", "Cancelled", "cancelled"]
            ))
            .all()
        )

        analyzed = 0
        warnings = 0
        reallocations = 0
        failures = 0

        for task in tasks:
            analyzed += 1

            # Existing schema does not yet have a dedicated progress column.
            # Use status and actual/estimated hours as the current progress signal.
            if task.status in ("In Progress", "in_progress"):
                if task.estimated_hours and task.estimated_hours > 0:
                    progress = min(100.0, (task.actual_hours or 0) / task.estimated_hours * 100)
                else:
                    progress = 25.0
            else:
                progress = 0.0

            risk = TimeAwareness.task_risk(task, progress)

            assignment = (
                self.db.query(TaskAssignment)
                .filter(
                    TaskAssignment.task_id == task.id,
                    TaskAssignment.assignment_status.in_(["Assigned", "In Progress"]),
                )
                .order_by(TaskAssignment.assigned_at.desc())
                .first()
            )
            employee_id = assignment.employee_id if assignment else None

            pending_too_long = (
                task.status in ("Pending", "pending")
                and task.created_at is not None
                and task.created_at.replace(tzinfo=None) < now - timedelta(days=2)
            )

            calendar_conflict = False
            if employee_id:
                calendar_conflict = not TimeAwareness.available_for_task(
                    self.db, employee_id, task
                )

            trigger_reasons = []
            if pending_too_long:
                trigger_reasons.append("task has remained pending for more than 2 days")
            if calendar_conflict:
                trigger_reasons.append("assigned employee has planned leave during the task window")
            if risk["risk"] in ("HIGH", "CRITICAL"):
                trigger_reasons.append(risk["reason"])

            if trigger_reasons:
                warnings += 1
                reason_text = "; ".join(trigger_reasons)
                self._notify(
                    employee_id,
                    f"Autonomous warning: {task.title}",
                    f"{reason_text}. Days remaining: {risk['days_remaining']}; progress estimate: {progress:.0f}%.",
                    "Autonomous Risk Warning",
                )
                self.db.add(AgentActivity(
                    agent_name="Autonomous Monitoring Agent",
                    activity_type="risk_analysis",
                    description=f"Analyzed '{task.title}' and detected: {reason_text}",
                    task_id=task.id,
                    employee_id=employee_id,
                    project_id=task.project_id,
                    activity_result={
                        "risk": risk,
                        "progress_percent": round(progress, 2),
                        "pending_too_long": pending_too_long,
                        "calendar_conflict": calendar_conflict,
                        "trigger_reasons": trigger_reasons,
                        "analyzed_at": now.isoformat(),
                    },
                    status="Completed",
                ))

            # Automatic reallocation is reserved for strong signals.
            should_reallocate = bool(assignment) and (
                calendar_conflict
                or risk["risk"] == "CRITICAL"
                or pending_too_long
            )

            if should_reallocate:
                old_employee_id = assignment.employee_id
                old_employee_name = (
                    assignment.employee.name
                    if assignment.employee
                    else f"Employee #{old_employee_id}"
                )
                try:
                    result = self.allocation_agent.allocate_task(
                        self.db,
                        task.id,
                        exclude_employee_ids={old_employee_id},
                        force_reallocation=True,
                        reason_context={
                            "trigger": "continuous_autonomous_monitoring",
                            "risk": risk,
                            "pending_too_long": pending_too_long,
                            "calendar_conflict": calendar_conflict,
                            "previous_employee_id": old_employee_id,
                            "checked_at": now.isoformat(),
                        },
                    )

                    assignment.assignment_status = "Reallocated"
                    if assignment.employee and (assignment.employee.current_workload or 0) > 0:
                        assignment.employee.current_workload -= 1

                    new_employee = result["assigned_employee"]
                    reallocations += 1

                    self._notify(
                        old_employee_id,
                        "Task automatically reallocated",
                        f"Task '{task.title}' was reassigned by the autonomous system because {reason_text}.",
                        "Autonomous Reallocation",
                    )
                    self._notify(
                        new_employee["id"],
                        "New task assigned automatically",
                        f"Task '{task.title}' was assigned to you automatically. Reason: {reason_text}.",
                        "Autonomous Assignment",
                    )

                    self.db.add(AgentActivity(
                        agent_name="Decision Agent",
                        activity_type="autonomous_reallocation",
                        description=f"Reallocated '{task.title}' from {old_employee_name} to {new_employee['name']}",
                        task_id=task.id,
                        employee_id=new_employee["id"],
                        project_id=task.project_id,
                        activity_result={
                            "decision": "REALLOCATE_TASK",
                            "reason": reason_text,
                            "risk": risk,
                            "calendar_conflict": calendar_conflict,
                            "pending_too_long": pending_too_long,
                            "previous_employee_id": old_employee_id,
                            "new_employee_id": new_employee["id"],
                            "allocation_score": result.get("allocation_score"),
                            "score_breakdown": result.get("score_breakdown"),
                            "candidate_scores": result.get("candidate_scores", []),
                        },
                        status="Completed",
                    ))
                except Exception as exc:
                    failures += 1
                    self.db.add(AgentActivity(
                        agent_name="Decision Agent",
                        activity_type="reallocation_failed",
                        description=f"Autonomous reallocation failed for '{task.title}'",
                        task_id=task.id,
                        employee_id=employee_id,
                        project_id=task.project_id,
                        activity_result={
                            "decision": "REALLOCATE_TASK",
                            "error": str(exc),
                            "trigger_reasons": trigger_reasons,
                        },
                        status="Failed",
                    ))

        self.db.commit()
        return {
            "analyzed_tasks": analyzed,
            "warnings": warnings,
            "reallocations": reallocations,
            "failures": failures,
            "checked_at": now.isoformat(),
        }
