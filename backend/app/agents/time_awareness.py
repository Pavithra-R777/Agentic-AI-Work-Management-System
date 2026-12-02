from datetime import date, datetime, timedelta

from app.models.employee_leave import EmployeeLeave


class TimeAwareness:
    """Calendar/deadline awareness shared by autonomous agents."""

    @staticmethod
    def today() -> date:
        return datetime.now().date()

    @staticmethod
    def leave_conflict(db, employee_id: int, start_date: date | None, end_date: date | None) -> bool:
        start = start_date or TimeAwareness.today()
        end = end_date or start
        return db.query(EmployeeLeave).filter(
            EmployeeLeave.employee_id == employee_id,
            EmployeeLeave.status != "Cancelled",
            EmployeeLeave.start_date <= end,
            EmployeeLeave.end_date >= start,
        ).first() is not None

    @staticmethod
    def available_for_task(db, employee_id: int, task) -> bool:
        if TimeAwareness.leave_conflict(
            db,
            employee_id,
            task.start_date,
            task.deadline,
        ):
            return False
        return True

    @staticmethod
    def task_risk(task, progress_percent: float = 0.0) -> dict:
        now = datetime.now()
        today = now.date()
        deadline = task.deadline

        if not deadline:
            return {
                "risk": "UNKNOWN",
                "days_remaining": None,
                "progress_gap": 0.0,
                "reason": "No deadline is configured",
            }

        days_remaining = (deadline - today).days
        progress = max(0.0, min(100.0, float(progress_percent or 0.0)))

        if task.status in ("Completed", "completed", "Cancelled", "cancelled"):
            return {
                "risk": "NONE",
                "days_remaining": days_remaining,
                "progress_gap": 0.0,
                "reason": "Task is already closed",
            }

        if days_remaining < 0:
            risk = "CRITICAL"
            reason = "Task is overdue"
        elif days_remaining == 0 and progress < 100:
            risk = "CRITICAL"
            reason = "Deadline is today and task is incomplete"
        elif days_remaining <= 1 and progress < 70:
            risk = "HIGH"
            reason = "Deadline is very near and progress is below 70%"
        elif days_remaining <= 3 and progress < 50:
            risk = "HIGH"
            reason = "Deadline is near and progress is below 50%"
        elif days_remaining <= 7 and progress < 30:
            risk = "MEDIUM"
            reason = "Progress is low for the remaining time"
        else:
            risk = "LOW"
            reason = "Progress is currently consistent with the available time"

        return {
            "risk": risk,
            "days_remaining": days_remaining,
            "progress_gap": round(max(0.0, 100.0 - progress), 2),
            "reason": reason,
        }
