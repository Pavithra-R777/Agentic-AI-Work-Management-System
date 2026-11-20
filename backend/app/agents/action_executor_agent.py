from typing import Dict, Any, List

from sqlalchemy.orm import Session

from app.models.task import Task
from app.models.employee import Employee
from app.models.agent_activity import AgentActivity
from app.models.notification import Notification
from app.models.task_assignment import TaskAssignment


class ActionExecutorAgent:
    AGENT_NAME = "Action Executor Agent"
    MODEL_VERSION = "Action-Executor-2.0"

    def execute(
        self,
        decision_result: Dict[str, Any],
        db: Session = None,
        agent_results: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """
        Execute autonomous actions based on the Decision Agent result.

        When a database session and agent results are available, the agent
        performs safe database-backed actions and records the execution.

        Without a database session, it returns a planning-only result.
        """

        if not decision_result:
            return {
                "agent": self.AGENT_NAME,
                "model_version": self.MODEL_VERSION,
                "execution_status": "NOT_EXECUTED",
                "decision": None,
                "priority": "Unknown",
                "actions_executed": [],
                "recommended_actions": [],
                "action_count": 0,
                "message": "No decision result was provided.",
            }

        decision = decision_result.get(
            "decision",
            "NO_ACTION"
        )

        priority = decision_result.get(
            "priority",
            "Low"
        )

        recommended_actions = decision_result.get(
            "recommended_actions",
            []
        )

        agent_results = agent_results or {}

        actions_executed: List[Dict[str, Any]] = []

        monitoring_result = agent_results.get(
            "monitoring",
            {}
        )

        progress_result = agent_results.get(
            "progress_monitoring",
            {}
        )

        bottlenecks = progress_result.get(
            "bottlenecks",
            []
        )

        monitoring_tasks = monitoring_result.get(
            "results",
            []
        )

        # ---------------------------------------------------------
        # TASK INTERVENTION
        # ---------------------------------------------------------
        if decision == "TASK_INTERVENTION":

            affected_task_ids = []

            for bottleneck in bottlenecks:
                task_id = bottleneck.get("task_id")

                if task_id is not None:
                    affected_task_ids.append(task_id)

            for task_result in monitoring_tasks:
                task_id = task_result.get("task_id")

                if task_id is None:
                    continue

                if task_result.get("overall_severity") in (
                    "Medium",
                    "High",
                    "Critical",
                ):
                    if task_id not in affected_task_ids:
                        affected_task_ids.append(task_id)

            # -----------------------------------------------------
            # REAL DATABASE ACTION: PRIORITIZE AFFECTED TASKS
            # -----------------------------------------------------
            if db is not None and affected_task_ids:

                updated_tasks = []

                for task_id in affected_task_ids:

                    task = (
                        db.query(Task)
                        .filter(Task.id == task_id)
                        .first()
                    )

                    if task is None:
                        continue

                    previous_priority = task.priority

                    if task.priority != "High":
                        task.priority = "High"

                    updated_tasks.append({
                        "task_id": task.id,
                        "task_title": task.title,
                        "previous_priority": previous_priority,
                        "new_priority": task.priority,
                    })

                    activity = AgentActivity(
                        agent_name=self.AGENT_NAME,
                        activity_type="TASK_PRIORITIZATION",
                        description=(
                            f"Task {task.id} was prioritized as High "
                            f"because the Decision Agent identified a "
                            f"task intervention."
                        ),
                        task_id=task.id,
                        employee_id=None,
                        project_id=task.project_id,
                        activity_result={
                            "decision": decision,
                            "priority": priority,
                            "previous_priority": previous_priority,
                            "new_priority": task.priority,
                        },
                        status="Completed",
                    )

                    db.add(activity)

                    assigned_employees = (
                        db.query(Employee)
                        .join(
                            Employee.task_assignments
                        )
                        .filter(
                            Task.id == task.id
                        )
                        .all()
                    )

                    for employee in assigned_employees:
                        notification = Notification(
                            employee_id=employee.id,
                            title="Task Intervention Required",
                            message=(
                                f"Task '{task.title}' has been "
                                f"prioritized for intervention."
                            ),
                            notification_type="Warning",
                            is_read=False,
                        )

                        db.add(notification)

                db.commit()

                actions_executed.append({
                    "action_type": "TASK_PRIORITIZATION",
                    "status": "EXECUTED",
                    "description": (
                        "Affected risk/bottleneck tasks were "
                        "prioritized as High."
                    ),
                    "affected_tasks": updated_tasks,
                })

            else:

                actions_executed.append({
                    "action_type": "TASK_REVIEW",
                    "status": "PLANNED",
                    "description": (
                        "Review the identified high-risk "
                        "bottleneck task(s)."
                    ),
                })

            # -----------------------------------------------------
            # TASK REASSIGNMENT
            # -----------------------------------------------------
            actions_executed.append({
                "action_type": "TASK_REASSIGNMENT_REVIEW",
                "status": "PLANNED",
                "description": (
                    "Consider task reassignment using the "
                    "Task Allocation Agent."
                ),
            })

            actions_executed.append({
                "action_type": "ENHANCED_TASK_MONITORING",
                "status": "PLANNED",
                "description": (
                    "Continue monitoring the affected task(s)."
                ),
            })

        # ---------------------------------------------------------
        # DEADLINE INTERVENTION
        # ---------------------------------------------------------
        elif decision == "DEADLINE_INTERVENTION":

            actions_executed.append({
                "action_type": "DEADLINE_REVIEW",
                "status": "PLANNED",
                "description": (
                    "Prioritize tasks contributing to "
                    "the deadline risk."
                ),
            })

            actions_executed.append({
                "action_type": "WORKLOAD_REVIEW",
                "status": "PLANNED",
                "description": (
                    "Review workload distribution."
                ),
            })

            actions_executed.append({
                "action_type": "TASK_REASSIGNMENT_REVIEW",
                "status": "PLANNED",
                "description": (
                    "Consider task reassignment if required."
                ),
            })

        # ---------------------------------------------------------
        # PERFORMANCE INTERVENTION
        # ---------------------------------------------------------
        elif decision == "PERFORMANCE_INTERVENTION":

            actions_executed.append({
                "action_type": "PERFORMANCE_REVIEW",
                "status": "PLANNED",
                "description": (
                    "Review employee performance factors."
                ),
            })

            actions_executed.append({
                "action_type": "PERFORMANCE_MONITORING",
                "status": "PLANNED",
                "description": (
                    "Monitor task completion and workload closely."
                ),
            })

        # ---------------------------------------------------------
        # ENHANCED MONITORING
        # ---------------------------------------------------------
        elif decision == "ENHANCED_MONITORING":

            actions_executed.append({
                "action_type": "RISK_MONITORING",
                "status": "PLANNED",
                "description": (
                    "Continue monitoring the identified task risks."
                ),
            })

            actions_executed.append({
                "action_type": "ANOMALY_REVIEW",
                "status": "PLANNED",
                "description": (
                    "Review anomalous task behaviour."
                ),
            })

        # ---------------------------------------------------------
        # PRIORITIZE BOTTLENECKS
        # ---------------------------------------------------------
        elif decision == "PRIORITIZE_BOTTLENECKS":

            affected_task_ids = [
                item.get("task_id")
                for item in bottlenecks
                if item.get("task_id") is not None
            ]

            if db is not None and affected_task_ids:

                updated_tasks = []

                for task_id in affected_task_ids:

                    task = (
                        db.query(Task)
                        .filter(Task.id == task_id)
                        .first()
                    )

                    if task is None:
                        continue

                    previous_priority = task.priority
                    task.priority = "High"

                    updated_tasks.append({
                        "task_id": task.id,
                        "task_title": task.title,
                        "previous_priority": previous_priority,
                        "new_priority": task.priority,
                    })

                    activity = AgentActivity(
                        agent_name=self.AGENT_NAME,
                        activity_type="BOTTLENECK_PRIORITIZATION",
                        description=(
                            f"Bottleneck task {task.id} was "
                            f"prioritized as High."
                        ),
                        task_id=task.id,
                        project_id=task.project_id,
                        activity_result={
                            "previous_priority": previous_priority,
                            "new_priority": task.priority,
                        },
                        status="Completed",
                    )

                    db.add(activity)

                db.commit()

                actions_executed.append({
                    "action_type": "BOTTLENECK_PRIORITIZATION",
                    "status": "EXECUTED",
                    "description": (
                        "Identified bottleneck tasks were "
                        "prioritized as High."
                    ),
                    "affected_tasks": updated_tasks,
                })

            else:

                actions_executed.append({
                    "action_type": "BOTTLENECK_PRIORITIZATION",
                    "status": "PLANNED",
                    "description": (
                        "Prioritize the identified bottleneck task(s)."
                    ),
                })

            actions_executed.append({
                "action_type": "BOTTLENECK_MONITORING",
                "status": "PLANNED",
                "description": (
                    "Monitor progress until bottlenecks are resolved."
                ),
            })

        # ---------------------------------------------------------
        # NO ACTION
        # ---------------------------------------------------------
        elif decision == "NO_ACTION":

            actions_executed.append({
                "action_type": "NORMAL_MONITORING",
                "status": "PLANNED",
                "description": (
                    "Continue normal project monitoring."
                ),
            })

        # ---------------------------------------------------------
        # UNKNOWN DECISION
        # ---------------------------------------------------------
        else:

            actions_executed.append({
                "action_type": "REVIEW_UNKNOWN_DECISION",
                "status": "PLANNED",
                "description": (
                    f"Review unsupported decision type: {decision}"
                ),
            })

        executed_count = sum(
            1
            for action in actions_executed
            if action.get("status") == "EXECUTED"
        )

        planned_count = sum(
            1
            for action in actions_executed
            if action.get("status") == "PLANNED"
        )

        if executed_count > 0:
            execution_status = "EXECUTED"
        else:
            execution_status = "PLANNED"

        return {
            "agent": self.AGENT_NAME,
            "model_version": self.MODEL_VERSION,
            "execution_status": execution_status,
            "decision": decision,
            "priority": priority,
            "actions_executed": actions_executed,
            "recommended_actions": recommended_actions,
            "action_count": len(actions_executed),
            "executed_count": executed_count,
            "planned_count": planned_count,
            "message": (
                f"Action execution completed for decision "
                f"{decision}. "
                f"{executed_count} action(s) executed and "
                f"{planned_count} action(s) remain planned."
            ),
        }


action_executor_agent = ActionExecutorAgent()