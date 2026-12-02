import os
import random
import re
from typing import Any

from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.task import Task
from app.models.task_assignment import TaskAssignment
from app.models.performance import Performance
from app.models.agent_activity import AgentActivity
from app.agents.time_awareness import TimeAwareness


class EpsilonGreedyTaskAllocationAgent:

    def __init__(self, epsilon: float = 0.15):
        self.epsilon = epsilon

    @staticmethod
    def tokenize(text: str) -> set[str]:
        return {
            word.lower()
            for word in re.findall(r"[a-zA-Z0-9]+", text or "")
            if len(word) > 2
        }

    def calculate_skill_match(self, employee: Employee, task: Task) -> float:
        employee_skills = self.tokenize(employee.skills or "")
        task_keywords = self.tokenize(
            f"{task.title} {task.description or ''}"
        )

        if not employee_skills or not task_keywords:
            return 0.5

        matching_skills = employee_skills.intersection(task_keywords)

        return len(matching_skills) / len(task_keywords)

    @staticmethod
    def calculate_capacity_score(employee: Employee) -> float:
        max_workload = employee.max_workload or 1
        current_workload = employee.current_workload or 0

        if max_workload <= 0:
            return 0.0

        utilization = current_workload / max_workload

        return max(0.0, min(1.0, 1.0 - utilization))

    @staticmethod
    def get_performance_score(db: Session, employee_id: int) -> float:
        performance = (
            db.query(Performance)
            .filter(Performance.employee_id == employee_id)
            .order_by(Performance.evaluated_at.desc())
            .first()
        )

        if not performance or performance.performance_score is None:
            return 0.5

        score = float(performance.performance_score)

        if score > 1:
            score = score / 100

        return max(0.0, min(1.0, score))

    @staticmethod
    def get_historical_reward(db: Session, employee_id: int) -> float:
        feedback_records = (
            db.query(AgentActivity)
            .filter(
                AgentActivity.agent_name == "Epsilon-Greedy Task Allocation Agent",
                AgentActivity.activity_type == "allocation_feedback",
                AgentActivity.employee_id == employee_id
            )
            .all()
        )

        rewards = []

        for record in feedback_records:
            result = record.activity_result or {}

            reward = result.get("reward")

            if reward is not None:
                rewards.append(float(reward))

        if not rewards:
            return 0.5

        return sum(rewards) / len(rewards)

    def calculate_allocation_score(
        self,
        db: Session,
        employee: Employee,
        task: Task
    ) -> dict[str, float]:

        skill_score = self.calculate_skill_match(employee, task)

        capacity_score = self.calculate_capacity_score(employee)

        performance_score = self.get_performance_score(
            db, employee.id
        )

        historical_reward = self.get_historical_reward(
            db, employee.id
        )

        weighted_score = (
            (0.40 * skill_score)
            + (0.25 * capacity_score)
            + (0.20 * performance_score)
            + (0.15 * historical_reward)
        )

        return {
            "skill_match": round(skill_score, 4),
            "capacity": round(capacity_score, 4),
            "performance": round(performance_score, 4),
            "historical_reward": round(historical_reward, 4),
            "weighted_score": round(weighted_score, 4)
        }

    def allocate_task(
        self,
        db: Session,
        task_id: int,
        exclude_employee_ids: set[int] | None = None,
        force_reallocation: bool = False,
        reason_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:

        task = db.query(Task).filter(Task.id == task_id).first()

        if not task:
            raise ValueError(f"Task with ID {task_id} not found")

        if task.status.lower() in ["completed", "cancelled"]:
            raise ValueError(
                f"Cannot allocate a task with status '{task.status}'"
            )

        existing_assignment = (
            db.query(TaskAssignment)
            .filter(
                TaskAssignment.task_id == task_id,
                TaskAssignment.assignment_status.in_(
                    ["Assigned", "In Progress"]
                )
            )
            .first()
        )

        if existing_assignment and not force_reallocation:
            raise ValueError(
                "This task already has an active assignment"
            )

        employees = (
            db.query(Employee)
            .filter(Employee.availability.is_(True))
            .all()
        )

        excluded = exclude_employee_ids or set()
        eligible_employees = [
            employee
            for employee in employees
            if employee.id not in excluded
            and (employee.current_workload or 0) < (employee.max_workload or 0)
            and TimeAwareness.available_for_task(db, employee.id, task)
        ]

        if not eligible_employees:
            raise ValueError("No eligible employees are available")

        employee_scores = []

        for employee in eligible_employees:
            score_details = self.calculate_allocation_score(
                db, employee, task
            )

            employee_scores.append({
                "employee": employee,
                "score_details": score_details
            })

        explore = random.random() < self.epsilon

        if explore:
            selected = random.choice(employee_scores)
            selection_strategy = "Exploration"
        else:
            selected = max(
                employee_scores,
                key=lambda item: item["score_details"]["weighted_score"]
            )
            selection_strategy = "Exploitation"

        selected_employee = selected["employee"]
        selected_score = selected["score_details"]["weighted_score"]

        assignment = TaskAssignment(
            task_id=task.id,
            employee_id=selected_employee.id,
            assignment_status="Assigned",
            allocation_score=selected_score
        )

        selected_employee.current_workload = (
            (selected_employee.current_workload or 0) + 1
        )

        activity = AgentActivity(
            agent_name="Epsilon-Greedy Task Allocation Agent",
            activity_type="task_allocation",
            description=(
                f"Task '{task.title}' allocated to "
                f"{selected_employee.name} using {selection_strategy}"
            ),
            task_id=task.id,
            employee_id=selected_employee.id,
            project_id=task.project_id,
            activity_result={
                "selection_strategy": selection_strategy,
                "epsilon": self.epsilon,
                "selected_employee_id": selected_employee.id,
                "allocation_score": selected_score,
                "score_breakdown": selected["score_details"],
                "reason_context": reason_context or {},
                "candidate_scores": [
                    {
                        "employee_id": item["employee"].id,
                        "employee_name": item["employee"].name,
                        "scores": item["score_details"]
                    }
                    for item in employee_scores
                ]
            },
            status="Completed"
        )

        try:
            db.add(assignment)
            db.add(activity)
            db.commit()
            db.refresh(assignment)

        except Exception:
            db.rollback()
            raise

        return {
            "message": "Task allocated successfully",
            "task_id": task.id,
            "task_title": task.title,
            "assigned_employee": {
                "id": selected_employee.id,
                "name": selected_employee.name
            },
            "assignment_id": assignment.id,
            "allocation_score": selected_score,
            "selection_strategy": selection_strategy,
            "score_breakdown": selected["score_details"],
            "candidate_scores": [
                {
                    "employee_id": item["employee"].id,
                    "employee_name": item["employee"].name,
                    "scores": item["score_details"]
                }
                for item in employee_scores
            ],
            "reason_context": reason_context or {},
            "epsilon": self.epsilon
        }


task_allocation_agent = EpsilonGreedyTaskAllocationAgent(
    epsilon=float(os.getenv("TASK_ALLOCATION_EPSILON", "0.15"))
)