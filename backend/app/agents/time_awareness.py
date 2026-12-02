from datetime import date, datetime, time, timedelta

from app.models.employee_leave import EmployeeLeave


class TimeAwareness:
    """Calendar/deadline awareness shared by autonomous agents."""

    @staticmethod
    def now() -> datetime:
        return datetime.now()

    @staticmethod
    def today() -> date:
        return TimeAwareness.now().date()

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
    def _deadline(task) -> datetime | None:
        value = task.deadline
        if value is None:
            return None
        if isinstance(value, datetime):
            return value
        return datetime.combine(value, time.max)

    @staticmethod
    def available_for_task(db, employee_id: int, task) -> bool:
        """Return True when the employee can reasonably finish remaining work before leave/deadline."""
        now = TimeAwareness.now()
        deadline = TimeAwareness._deadline(task)

        leave = db.query(EmployeeLeave).filter(
            EmployeeLeave.employee_id == employee_id,
            EmployeeLeave.status != "Cancelled",
            EmployeeLeave.start_date <= (deadline.date() if deadline else now.date()),
            EmployeeLeave.end_date >= now.date(),
        ).order_by(EmployeeLeave.start_date.asc()).first()

        finish_by = deadline

        if leave:
            leave_start = datetime.combine(leave.start_date, time.min)
            if leave_start <= now:
                return False
            finish_by = min(finish_by, leave_start) if finish_by else leave_start

        if not finish_by:
            return True

        if finish_by <= now:
            return False

        estimated = float(task.estimated_hours or 8)
        completed = float(task.actual_hours or 0)
        progress = float(task.progress_percent or 0)
        remaining_hours = max(0.0, estimated - completed)
        if progress > 0:
            remaining_hours = min(remaining_hours, estimated * max(0.0, 1.0 - progress / 100.0))

        available_hours = max(0.0, (finish_by - now).total_seconds() / 3600.0)
        return available_hours >= remaining_hours

    @staticmethod
    def task_risk(task, progress_percent: float = 0.0) -> dict:
        now = TimeAwareness.now()
        deadline = TimeAwareness._deadline(task)

        if not deadline:
            return {
                "risk": "UNKNOWN",
                "hours_remaining": None,
                "minutes_remaining": None,
                "progress_gap": 0.0,
                "reason": "No deadline is configured",
            }

        progress = max(0.0, min(100.0, float(progress_percent or 0.0)))

        if task.status in ("Completed", "completed", "Cancelled", "cancelled"):
            seconds_remaining = int((deadline - now).total_seconds())
            return {
                "risk": "NONE",
                "hours_remaining": round(max(0, seconds_remaining) / 3600, 2),
                "minutes_remaining": max(0, seconds_remaining // 60),
                "progress_gap": 0.0,
                "reason": "Task is already closed",
            }

        seconds_remaining = int((deadline - now).total_seconds())
        hours_remaining = seconds_remaining / 3600.0

        if seconds_remaining < 0:
            risk = "CRITICAL"
            reason = "Task is overdue"
        elif hours_remaining <= 2 and progress < 100:
            risk = "CRITICAL"
            reason = "Less than 2 hours remain and the task is incomplete"
        elif hours_remaining <= 8 and progress < 70:
            risk = "HIGH"
            reason = "Deadline is within 8 hours and progress is below 70%"
        elif hours_remaining <= 24 and progress < 50:
            risk = "HIGH"
            reason = "Deadline is within 24 hours and progress is below 50%"
        elif hours_remaining <= 72 and progress < 30:
            risk = "MEDIUM"
            reason = "Deadline is within 3 days and progress is below 30%"
        else:
            risk = "LOW"
            reason = "Progress is currently consistent with the available time"

        return {
            "risk": risk,
            "hours_remaining": round(max(0.0, hours_remaining), 2),
            "minutes_remaining": max(0, seconds_remaining // 60),
            "progress_gap": round(max(0.0, 100.0 - progress), 2),
            "reason": reason,
        }
