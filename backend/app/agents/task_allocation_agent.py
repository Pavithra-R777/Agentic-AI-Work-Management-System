import os, random, re
from datetime import datetime
from typing import Any
from sqlalchemy.orm import Session
from app.models.employee import Employee
from app.models.task import Task
from app.models.task_assignment import TaskAssignment
from app.models.performance import Performance
from app.models.agent_activity import AgentActivity
from app.agents.time_awareness import TimeAwareness

class EpsilonGreedyTaskAllocationAgent:
    def __init__(self, epsilon: float = 0.15): self.epsilon = epsilon
    @staticmethod
    def tokenize(text: str) -> set[str]:
        return {w.lower() for w in re.findall(r"[a-zA-Z0-9]+", text or "") if len(w) > 2}
    def calculate_skill_match(self, employee, task):
        es=self.tokenize(employee.skills or ""); tk=self.tokenize(f"{task.title} {task.description or ''}")
        return 0.5 if not es or not tk else len(es.intersection(tk))/len(tk)
    @staticmethod
    def calculate_capacity_score(employee):
        m=employee.max_workload or 1; c=employee.current_workload or 0
        return 0.0 if m<=0 else max(0.0,min(1.0,1.0-c/m))
    @staticmethod
    def get_performance_score(db, employee_id):
        p=db.query(Performance).filter(Performance.employee_id==employee_id).order_by(Performance.evaluated_at.desc()).first()
        if not p or p.performance_score is None: return 0.5
        s=float(p.performance_score); s=s/100 if s>1 else s
        return max(0.0,min(1.0,s))
    @staticmethod
    def get_historical_reward(db, employee_id):
        rs=db.query(AgentActivity).filter(AgentActivity.agent_name=="Epsilon-Greedy Task Allocation Agent",AgentActivity.activity_type=="allocation_feedback",AgentActivity.employee_id==employee_id).all()
        vals=[float((r.activity_result or {}).get("reward")) for r in rs if (r.activity_result or {}).get("reward") is not None]
        return sum(vals)/len(vals) if vals else 0.5
    def calculate_allocation_score(self, db, employee, task):
        a=self.calculate_skill_match(employee,task); b=self.calculate_capacity_score(employee); c=self.get_performance_score(db,employee.id); d=self.get_historical_reward(db,employee.id)
        return {"skill_match":round(a,4),"capacity":round(b,4),"performance":round(c,4),"historical_reward":round(d,4),"weighted_score":round(0.4*a+0.25*b+0.2*c+0.15*d,4)}
    def allocate_task(self, db: Session, task_id: int, exclude_employee_ids: set[int]|None=None, force_reallocation: bool=False, reason_context: dict[str,Any]|None=None):
        task=db.query(Task).filter(Task.id==task_id).first()
        if not task: raise ValueError(f"Task with ID {task_id} not found")
        if task.status.lower() in ["completed","cancelled"]: raise ValueError(f"Cannot allocate a task with status '{task.status}'")
        active=db.query(TaskAssignment).filter(TaskAssignment.task_id==task_id,TaskAssignment.assignment_status.in_(["Assigned","In Progress"])).order_by(TaskAssignment.assigned_at.desc()).first()
        if active and not force_reallocation: raise ValueError("This task already has an active assignment")
        excluded=exclude_employee_ids or set()
        eligible=[e for e in db.query(Employee).filter(Employee.availability.is_(True), Employee.employment_status == "Active").all() if e.id not in excluded and (e.current_workload or 0)<(e.max_workload or 0) and TimeAwareness.available_for_task(db,e.id,task)]
        if not eligible: raise ValueError("No eligible employees are available for this task window")
        scored=[{"employee":e,"score_details":self.calculate_allocation_score(db,e,task)} for e in eligible]
        explore=random.random()<self.epsilon
        selected=random.choice(scored) if explore else max(scored,key=lambda x:x["score_details"]["weighted_score"])
        strategy="Exploration" if explore else "Exploitation"
        emp=selected["employee"]; score=selected["score_details"]["weighted_score"]
        assignment=TaskAssignment(task_id=task.id,employee_id=emp.id,assignment_status="Assigned",allocation_score=score)
        emp.current_workload=(emp.current_workload or 0)+1
        candidates=[{"employee_id":x["employee"].id,"employee_name":x["employee"].name,"scores":x["score_details"]} for x in scored]
        result={"selection_strategy":strategy,"epsilon":self.epsilon,"selected_employee_id":emp.id,"allocation_score":score,"score_breakdown":selected["score_details"],"candidate_scores":candidates,"decision_time":datetime.now().isoformat(),"reason_context":reason_context or {},"calendar_aware":True}
        db.add(assignment); db.add(AgentActivity(agent_name="Epsilon-Greedy Task Allocation Agent",activity_type="task_reallocation" if force_reallocation else "task_allocation",description=f"Task '{task.title}' {'reallocated' if force_reallocation else 'allocated'} to {emp.name} using {strategy}",task_id=task.id,employee_id=emp.id,project_id=task.project_id,activity_result=result,status="Completed"))
        db.commit(); db.refresh(assignment)
        return {"message":"Task reallocated successfully" if force_reallocation else "Task allocated successfully","task_id":task.id,"task_title":task.title,"assigned_employee":{"id":emp.id,"name":emp.name},"assignment_id":assignment.id,"allocation_score":score,"selection_strategy":strategy,"score_breakdown":selected["score_details"],"candidate_scores":candidates,"epsilon":self.epsilon}

task_allocation_agent=EpsilonGreedyTaskAllocationAgent(epsilon=float(os.getenv("TASK_ALLOCATION_EPSILON","0.15")))
