from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.agents.time_awareness import TimeAwareness
from app.agents.task_allocation_agent import EpsilonGreedyTaskAllocationAgent
from app.models.task import Task
from app.models.task_assignment import TaskAssignment
from app.models.notification import Notification
from app.models.agent_activity import AgentActivity

class AutonomousMonitorAgent:
    def __init__(self, db: Session):
        self.db=db
        self.allocation_agent=EpsilonGreedyTaskAllocationAgent()

    def _notify(self, employee_id, title, message, notification_type):
        if not employee_id:
            return
        recent = self.db.query(Notification).filter(
            Notification.employee_id == employee_id,
            Notification.title == title,
            Notification.notification_type == notification_type,
            Notification.is_read.is_(False),
        ).order_by(Notification.created_at.desc()).first()
        if recent:
            return
        self.db.add(Notification(
            employee_id=employee_id,
            title=title,
            message=message,
            notification_type=notification_type,
            is_read=False,
        ))

    def _notify_manager(self, task, title, message):
        manager_id = task.project.manager_id if task.project else None
        self._notify(manager_id, title, message, "Autonomous Manager Alert")

    def _recent_activity(self, task_id, activity_type, hours):
        cutoff=datetime.now()-timedelta(hours=hours)
        return self.db.query(AgentActivity).filter(
            AgentActivity.task_id==task_id,
            AgentActivity.activity_type==activity_type,
            AgentActivity.created_at>=cutoff
        ).first() is not None

    def run_cycle(self):
        tasks=self.db.query(Task).filter(Task.status.notin_(["Completed","completed","Cancelled","cancelled"])).all()
        analyzed=warnings=reallocations=0
        now=datetime.now()
        for task in tasks:
            analyzed+=1
            progress=float(task.progress_percent or 0)
            risk=TimeAwareness.task_risk(task,progress)
            assignment=self.db.query(TaskAssignment).filter(
                TaskAssignment.task_id==task.id,
                TaskAssignment.assignment_status.in_(["Assigned","In Progress"])
            ).order_by(TaskAssignment.assigned_at.desc()).first()
            employee_id=assignment.employee_id if assignment else None
            calendar_conflict=bool(employee_id and (not assignment.employee.availability or assignment.employee.employment_status != "Active" or not TimeAwareness.available_for_task(self.db,employee_id,task)))
            stagnant=bool(
                progress < 100 and (
                    (task.last_progress_at and task.last_progress_at < now-timedelta(days=2)) or
                    (not task.last_progress_at and task.created_at and task.created_at.replace(tzinfo=None) < now-timedelta(days=2))
                )
            )

            needs_warning=risk["risk"] in ("MEDIUM","HIGH","CRITICAL") or calendar_conflict or stagnant
            if needs_warning and not self._recent_activity(task.id,"risk_analysis",12):
                warnings+=1
                reasons=[risk["reason"]]
                if stagnant: reasons.append("no recent progress update")
                if calendar_conflict: reasons.append("assigned employee has planned leave during the task window")
                reason="; ".join(reasons)
                self._notify(employee_id,f"Autonomous task warning: {task.title}",f"{reason}. Time remaining: {risk.get('hours_remaining')} hour(s); progress: {progress:.0f}%.","Autonomous Risk Warning")
                self.db.add(AgentActivity(agent_name="Autonomous Monitoring Agent",activity_type="risk_analysis",description=f"Analyzed '{task.title}' and detected {risk['risk']} risk",task_id=task.id,employee_id=employee_id,project_id=task.project_id,activity_result={"risk":risk,"progress_percent":progress,"calendar_conflict":calendar_conflict,"stagnant":stagnant,"analyzed_at":now.isoformat()},status="Completed"))

            should_reallocate=bool(
                assignment and
                not self._recent_activity(task.id,"autonomous_reallocation",24) and
                (calendar_conflict or risk["risk"]=="CRITICAL" or (risk["risk"]=="HIGH" and (progress<30 or stagnant)))
            )
            if should_reallocate:
                old_id=assignment.employee_id
                old_name=assignment.employee.name if assignment.employee else f"Employee #{old_id}"
                try:
                    result=self.allocation_agent.allocate_task(
                        self.db,task.id,exclude_employee_ids={old_id},force_reallocation=True,
                        reason_context={"trigger":"autonomous_monitoring","risk":risk,"calendar_conflict":calendar_conflict,"stagnant":stagnant,"previous_employee_id":old_id}
                    )
                    assignment.assignment_status="Reallocated"
                    if assignment.employee and (assignment.employee.current_workload or 0)>0:
                        assignment.employee.current_workload-=1
                    new_id=result["assigned_employee"]["id"]
                    self._notify(old_id,"Task automatically reallocated",f"Task '{task.title}' was reallocated by the autonomous system because the current assignment became high risk.","Autonomous Reallocation")
                    self._notify(new_id,"New task assigned automatically",f"Task '{task.title}' was assigned to you by the autonomous system after risk analysis.","Autonomous Assignment")
                    self._notify_manager(task,"Task automatically reallocated",f"Task '{task.title}' was reallocated from {old_name} to {result['assigned_employee']['name']} after autonomous risk analysis.")
                    self.db.add(AgentActivity(
                        agent_name="Decision Agent",activity_type="autonomous_reallocation",
                        description=f"Reallocated '{task.title}' from {old_name} to {result['assigned_employee']['name']}",
                        task_id=task.id,employee_id=new_id,project_id=task.project_id,
                        activity_result={"decision":"REALLOCATE_TASK","reason":risk,"calendar_conflict":calendar_conflict,"stagnant":stagnant,"previous_employee_id":old_id,"new_employee_id":new_id,"new_allocation_score":result.get("allocation_score"),"candidate_scores":result.get("candidate_scores",[])},
                        status="Completed"
                    ))
                    reallocations+=1
                except Exception as exc:
                    self.db.add(AgentActivity(agent_name="Decision Agent",activity_type="reallocation_failed",description=f"Autonomous reallocation failed for '{task.title}'",task_id=task.id,employee_id=employee_id,project_id=task.project_id,activity_result={"decision":"REALLOCATE_TASK","error":str(exc),"reason":risk},status="Failed"))
                    self._notify_manager(task,"Manager action required",f"Task '{task.title}' could not be automatically reallocated. No suitable available employee was found. Please review the task assignment.")
        self.db.commit()
        return {"analyzed_tasks":analyzed,"warnings":warnings,"reallocations":reallocations,"checked_at":now.isoformat()}
