from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.agents.time_awareness import TimeAwareness
from app.agents.task_allocation_agent import EpsilonGreedyTaskAllocationAgent
from app.models.task import Task
from app.models.task_assignment import TaskAssignment
from app.models.notification import Notification
from app.models.agent_activity import AgentActivity

class AutonomousMonitorAgent:
    def __init__(self, db: Session):
        self.db=db; self.allocation_agent=EpsilonGreedyTaskAllocationAgent()
    def _notify(self, employee_id, title, message, notification_type):
        self.db.add(Notification(employee_id=employee_id,title=title,message=message,notification_type=notification_type,is_read=False))
    def run_cycle(self):
        tasks=self.db.query(Task).filter(Task.status.notin_(["Completed","completed","Cancelled","cancelled"])).all()
        analyzed=warnings=reallocations=0
        for task in tasks:
            analyzed+=1; progress=float(task.progress_percent or 0); risk=TimeAwareness.task_risk(task,progress)
            assignment=self.db.query(TaskAssignment).filter(TaskAssignment.task_id==task.id,TaskAssignment.assignment_status.in_(["Assigned","In Progress"])).order_by(TaskAssignment.assigned_at.desc()).first()
            employee_id=assignment.employee_id if assignment else None
            calendar_conflict=bool(employee_id and not TimeAwareness.available_for_task(self.db,employee_id,task))
            if risk["risk"] in ("MEDIUM","HIGH","CRITICAL") or calendar_conflict:
                warnings+=1
                reason=risk["reason"] + ("; assigned employee has planned leave during the task window" if calendar_conflict else "")
                self._notify(employee_id,f"Autonomous task warning: {task.title}",f"{reason}. Remaining days: {risk['days_remaining']}; progress: {progress:.0f}%.","Autonomous Risk Warning")
                self.db.add(AgentActivity(agent_name="Autonomous Monitoring Agent",activity_type="risk_analysis",description=f"Analyzed '{task.title}' and detected {risk['risk']} risk",task_id=task.id,employee_id=employee_id,project_id=task.project_id,activity_result={"risk":risk,"progress_percent":progress,"calendar_conflict":calendar_conflict,"analyzed_at":datetime.now().isoformat()},status="Completed"))
            should_reallocate=bool(assignment and (calendar_conflict or risk["risk"]=="CRITICAL" or (risk["risk"]=="HIGH" and (progress<30 or (task.last_progress_at and task.last_progress_at<datetime.now()-timedelta(days=2))))))
            if should_reallocate:
                old_id=assignment.employee_id; old_name=assignment.employee.name if assignment.employee else f"Employee #{old_id}"
                try:
                    result=self.allocation_agent.allocate_task(self.db,task.id,exclude_employee_ids={old_id},force_reallocation=True,reason_context={"trigger":"autonomous_monitoring","risk":risk,"calendar_conflict":calendar_conflict,"previous_employee_id":old_id})
                    assignment.assignment_status="Reallocated"
                    if assignment.employee and (assignment.employee.current_workload or 0)>0: assignment.employee.current_workload-=1
                    new_id=result["assigned_employee"]["id"]
                    self._notify(old_id,"Task automatically reallocated",f"Task '{task.title}' was reallocated because {risk['reason'].lower()}.","Autonomous Reallocation")
                    self._notify(new_id,"New task assigned automatically",f"Task '{task.title}' was assigned to you by the autonomous system.","Autonomous Assignment")
                    self.db.add(AgentActivity(agent_name="Decision Agent",activity_type="autonomous_reallocation",description=f"Reallocated '{task.title}' from {old_name} to {result['assigned_employee']['name']}",task_id=task.id,employee_id=new_id,project_id=task.project_id,activity_result={"decision":"REALLOCATE_TASK","reason":risk,"calendar_conflict":calendar_conflict,"previous_employee_id":old_id,"new_employee_id":new_id,"new_allocation_score":result.get("allocation_score"),"candidate_scores":result.get("candidate_scores",[])},status="Completed"))
                    reallocations+=1
                except Exception as exc:
                    self.db.add(AgentActivity(agent_name="Decision Agent",activity_type="reallocation_failed",description=f"Autonomous reallocation failed for '{task.title}'",task_id=task.id,employee_id=employee_id,project_id=task.project_id,activity_result={"decision":"REALLOCATE_TASK","error":str(exc),"reason":risk},status="Failed")
        self.db.commit()
        return {"analyzed_tasks":analyzed,"warnings":warnings,"reallocations":reallocations,"checked_at":datetime.now().isoformat()}
