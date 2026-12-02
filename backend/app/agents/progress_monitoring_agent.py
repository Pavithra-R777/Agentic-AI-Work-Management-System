from datetime import date, datetime, time

from sqlalchemy.orm import Session

from app.models.project import Project
from app.models.task import Task
from app.models.task_assignment import TaskAssignment
from app.models.agent_activity import AgentActivity


class ProgressMonitoringAgent:
    """
    Progress Monitoring Agent

    Monitors project progress using actual project, task,
    and task-assignment data from the database.

    The agent identifies:
    - completion percentage
    - pending tasks
    - overdue tasks
    - delayed tasks
    - bottlenecks
    - workload/progress imbalance
    - deadline risk
    """

    COMPLETED_STATUSES = {
        "Completed",
        "Complete",
        "Done",
        "Closed",
    }

    PENDING_STATUSES = {
        "Pending",
        "Assigned",
        "Not Started",
    }

    IN_PROGRESS_STATUSES = {
        "In Progress",
        "In-Progress",
        "Started",
    }

    def __init__(self, db: Session):
        self.db = db

    # ---------------------------------------------------------
    # PUBLIC METHOD
    # ---------------------------------------------------------

    def monitor_project(self, project_id: int):
        """
        Monitor a single project and return a complete
        progress analysis.
        """

        project = (
            self.db.query(Project)
            .filter(Project.id == project_id)
            .first()
        )

        if not project:
            raise ValueError(f"Project {project_id} not found")

        tasks = (
            self.db.query(Task)
            .filter(Task.project_id == project_id)
            .all()
        )

        now = datetime.now()

        total_tasks = len(tasks)

        completed_tasks = [
            task for task in tasks
            if self._is_completed(task.status)
        ]

        pending_tasks = [
            task for task in tasks
            if self._is_pending(task.status)
        ]

        in_progress_tasks = [
            task for task in tasks
            if self._is_in_progress(task.status)
        ]

        overdue_tasks = [
            task for task in tasks
            if self._is_overdue(task, now)
        ]

        delayed_tasks = [
            task for task in tasks
            if self._is_delayed(task, now)
        ]

        completion_percentage = self._calculate_completion(
            total_tasks,
            len(completed_tasks)
        )

        bottlenecks = self._identify_bottlenecks(
            tasks,
            now
        )

        workload_analysis = self._analyze_workload(
            tasks
        )

        deadline_risk = self._calculate_deadline_risk(
            project=project,
            completion_percentage=completion_percentage,
            total_tasks=total_tasks,
            overdue_count=len(overdue_tasks),
            now=now
        )

        overall_status = self._determine_overall_status(
            completion_percentage=completion_percentage,
            overdue_count=len(overdue_tasks),
            delayed_count=len(delayed_tasks),
            deadline_risk=deadline_risk["risk_level"]
        )

        result = {
            "project_id": project.id,
            "project_name": project.name,
            "project_status": project.status,
            "project_priority": project.priority,

            "progress": {
                "total_tasks": total_tasks,
                "completed_tasks": len(completed_tasks),
                "pending_tasks": len(pending_tasks),
                "in_progress_tasks": len(in_progress_tasks),
                "completion_percentage": completion_percentage,
            },

            "delays": {
                "overdue_tasks": len(overdue_tasks),
                "delayed_tasks": len(delayed_tasks),
                "overdue_task_ids": [
                    task.id for task in overdue_tasks
                ],
                "delayed_task_ids": [
                    task.id for task in delayed_tasks
                ],
            },

            "bottlenecks": bottlenecks,

            "workload_analysis": workload_analysis,

            "deadline_risk": deadline_risk,

            "overall_status": overall_status,

            "evaluated_at": datetime.utcnow().isoformat(),
        }

        self._log_activity(
            project_id=project.id,
            result=result
        )

        return result

    # ---------------------------------------------------------
    # STATUS HELPERS
    # ---------------------------------------------------------

    def _normalize_status(self, status):
        if not status:
            return ""

        return status.strip().lower()

    def _is_completed(self, status):
        normalized = self._normalize_status(status)

        return normalized in {
            value.lower()
            for value in self.COMPLETED_STATUSES
        }

    def _is_pending(self, status):
        normalized = self._normalize_status(status)

        return normalized in {
            value.lower()
            for value in self.PENDING_STATUSES
        }

    def _is_in_progress(self, status):
        normalized = self._normalize_status(status)

        return normalized in {
            value.lower()
            for value in self.IN_PROGRESS_STATUSES
        }

    # ---------------------------------------------------------
    # COMPLETION
    # ---------------------------------------------------------

    def _calculate_completion(
        self,
        total_tasks: int,
        completed_tasks: int
    ):

        if total_tasks == 0:
            return 0.0

        percentage = (
            completed_tasks / total_tasks
        ) * 100

        return round(percentage, 2)

    # ---------------------------------------------------------
    # OVERDUE DETECTION
    # ---------------------------------------------------------

    def _is_overdue(self, task, now):
        """
        A task is overdue when:
        - it has a deadline
        - deadline has passed
        - task is not completed
        """

        if not task.deadline:
            return False

        if self._is_completed(task.status):
            return False

        deadline = task.deadline if isinstance(task.deadline, datetime) else datetime.combine(task.deadline, time.max)
        return deadline < now

    # ---------------------------------------------------------
    # DELAY DETECTION
    # ---------------------------------------------------------

    def _is_delayed(self, task, now):
        """
        A task is considered delayed when:
        - actual hours exceed estimated hours, OR
        - its deadline has passed while incomplete.
        """

        if self._is_overdue(task, now):
            return True

        if (
            task.estimated_hours is not None
            and task.actual_hours is not None
            and task.actual_hours > task.estimated_hours
        ):
            return True

        return False

    # ---------------------------------------------------------
    # BOTTLENECK DETECTION
    # ---------------------------------------------------------

    def _identify_bottlenecks(self, tasks, today):
        """
        Identify tasks that may be blocking project progress.

        A task is considered a bottleneck candidate when:
        - it is overdue, OR
        - it is delayed, OR
        - it is high priority and still incomplete.
        """

        bottlenecks = []

        for task in tasks:

            if self._is_completed(task.status):
                continue

            reasons = []

            if self._is_overdue(task, today):
                reasons.append("overdue")

            if self._is_delayed(task, today):
                reasons.append("delayed")

            if (
                task.priority
                and task.priority.strip().lower()
                in {"high", "critical"}
            ):
                reasons.append("high_priority_incomplete")

            if reasons:

                assignments = (
                    self.db.query(TaskAssignment)
                    .filter(
                        TaskAssignment.task_id == task.id
                    )
                    .all()
                )

                bottlenecks.append({
                    "task_id": task.id,
                    "task_title": task.title,
                    "status": task.status,
                    "priority": task.priority,
                    "deadline": (
                        task.deadline.isoformat()
                        if task.deadline
                        else None
                    ),
                    "assigned_employee_ids": [
                        assignment.employee_id
                        for assignment in assignments
                    ],
                    "reasons": reasons,
                })

        return bottlenecks

    # ---------------------------------------------------------
    # WORKLOAD ANALYSIS
    # ---------------------------------------------------------

    def _analyze_workload(self, tasks):

        employee_workload = {}

        for task in tasks:

            assignments = (
                self.db.query(TaskAssignment)
                .filter(
                    TaskAssignment.task_id == task.id
                )
                .all()
            )

            for assignment in assignments:

                employee_id = assignment.employee_id

                if employee_id not in employee_workload:
                    employee_workload[employee_id] = {
                        "assigned_tasks": 0,
                        "completed_tasks": 0,
                        "pending_tasks": 0,
                        "in_progress_tasks": 0,
                    }

                employee_workload[
                    employee_id
                ]["assigned_tasks"] += 1

                if self._is_completed(task.status):

                    employee_workload[
                        employee_id
                    ]["completed_tasks"] += 1

                elif self._is_in_progress(task.status):

                    employee_workload[
                        employee_id
                    ]["in_progress_tasks"] += 1

                else:

                    employee_workload[
                        employee_id
                    ]["pending_tasks"] += 1

        # Calculate individual progress
        for employee_id, data in employee_workload.items():

            assigned = data["assigned_tasks"]
            completed = data["completed_tasks"]

            if assigned > 0:
                data["completion_percentage"] = round(
                    (completed / assigned) * 100,
                    2
                )
            else:
                data["completion_percentage"] = 0.0

        imbalance = self._detect_workload_imbalance(
            employee_workload
        )

        return {
            "employees": employee_workload,
            "imbalance_detected": imbalance["detected"],
            "imbalance_reason": imbalance["reason"],
        }

    # ---------------------------------------------------------
    # WORKLOAD IMBALANCE
    # ---------------------------------------------------------

    def _detect_workload_imbalance(self, employee_workload):

        if len(employee_workload) < 2:
            return {
                "detected": False,
                "reason": None,
            }

        workloads = [
            data["assigned_tasks"]
            for data in employee_workload.values()
        ]

        max_workload = max(workloads)
        min_workload = min(workloads)

        # Significant difference in assigned task count
        if min_workload == 0 and max_workload > 0:

            return {
                "detected": True,
                "reason": (
                    "Some assigned employees have no "
                    "tasks while others have active assignments."
                ),
            }

        if max_workload >= min_workload * 2:

            return {
                "detected": True,
                "reason": (
                    "Task assignments are unevenly distributed "
                    "across employees."
                ),
            }

        return {
            "detected": False,
            "reason": None,
        }

    # ---------------------------------------------------------
    # DEADLINE RISK
    # ---------------------------------------------------------

    def _calculate_deadline_risk(
        self,
        project,
        completion_percentage,
        total_tasks,
        overdue_count,
        now
    ):

        if not project.deadline:

            return {
                "risk_level": "Unknown",
                "days_remaining": None,
                "reason": "Project deadline is not defined.",
            }

        project_deadline = project.deadline if isinstance(project.deadline, datetime) else datetime.combine(project.deadline, time.max)
        hours_remaining = (project_deadline - now).total_seconds() / 3600.0
        days_remaining = int(hours_remaining // 24)

        # Already past deadline
        if hours_remaining < 0:

            return {
                "risk_level": "Critical",
                "days_remaining": days_remaining,
                "reason": "Project deadline has already passed.",
            }

        # Existing overdue tasks
        if overdue_count > 0:

            if hours_remaining <= 168:

                return {
                    "risk_level": "Critical",
                    "days_remaining": days_remaining,
                    "reason": (
                        "Overdue tasks exist and the "
                        "project deadline is approaching."
                    ),
                }

            return {
                "risk_level": "High",
                "days_remaining": days_remaining,
                "reason": (
                    "One or more project tasks are overdue."
                ),
            }

        # Deadline is very close with low progress
        if days_remaining <= 7:

            if completion_percentage < 80:

                return {
                    "risk_level": "High",
                    "days_remaining": days_remaining,
                    "reason": (
                        "The deadline is within one week "
                        "and project completion is below 80%."
                    ),
                }

            return {
                "risk_level": "Medium",
                "days_remaining": days_remaining,
                "reason": (
                    "The deadline is approaching."
                ),
            }

        # Longer deadline but low progress
        if hours_remaining <= 720:

            if completion_percentage < 50:

                return {
                    "risk_level": "Medium",
                    "days_remaining": days_remaining,
                    "reason": (
                        "Project progress is below 50% "
                        "with less than 30 days remaining."
                    ),
                }

        return {
            "risk_level": "Low",
            "days_remaining": days_remaining,
            "reason": "Project progress is currently within acceptable limits.",
        }

    # ---------------------------------------------------------
    # OVERALL PROJECT STATUS
    # ---------------------------------------------------------

    def _determine_overall_status(
        self,
        completion_percentage,
        overdue_count,
        delayed_count,
        deadline_risk
    ):

        if deadline_risk == "Critical":

            return "Critical Risk"

        if deadline_risk == "High":

            return "At Risk"

        if overdue_count > 0 or delayed_count > 0:

            return "Needs Attention"

        if completion_percentage >= 100:

            return "Completed"

        if completion_percentage >= 75:

            return "On Track"

        return "In Progress"

    # ---------------------------------------------------------
    # AGENT ACTIVITY LOGGING
    # ---------------------------------------------------------

    def _log_activity(self, project_id, result):

        activity = AgentActivity(
            agent_name="Progress Monitoring Agent",
            activity_type="progress_monitoring",
            description=(
                f"Progress monitoring completed for project "
                f"{project_id}"
            ),
            project_id=project_id,
            activity_result=result,
            status="Completed",
        )

        self.db.add(activity)
        self.db.commit()
        self.db.refresh(activity)