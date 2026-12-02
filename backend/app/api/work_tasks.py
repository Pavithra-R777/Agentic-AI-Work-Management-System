from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.models.task import Task
from app.models.project import Project
from app.models.task_assignment import TaskAssignment
from app.models.employee import Employee
from app.models.agent_activity import AgentActivity

router=APIRouter(prefix="/work",tags=["Transparent Work View"])

@router.get("/tasks")
def work_tasks(db:Session=Depends(get_db)):
    tasks=db.query(Task).order_by(Task.project_id,Task.deadline.asc().nullslast(),Task.id).all()
    output=[]
    for task in tasks:
        assignment=db.query(TaskAssignment).filter(TaskAssignment.task_id==task.id,TaskAssignment.assignment_status.in_(["Assigned","In Progress"])).order_by(TaskAssignment.assigned_at.desc()).first()
        activity=db.query(AgentActivity).filter(AgentActivity.task_id==task.id,AgentActivity.activity_type.in_(["task_allocation","task_reallocation","autonomous_reallocation"])).order_by(AgentActivity.created_at.desc()).first()
        output.append({
            "id":task.id,"title":task.title,"description":task.description,"project_id":task.project_id,
            "project_name":task.project.name if task.project else None,"status":task.status,"priority":task.priority,
            "start_date":task.start_date,"deadline":task.deadline,"estimated_hours":task.estimated_hours,
            "actual_hours":task.actual_hours,"progress_percent":task.progress_percent,"last_progress_at":task.last_progress_at,
            "assigned_employee":({"id":assignment.employee.id,"name":assignment.employee.name,"email":assignment.employee.email} if assignment and assignment.employee else None),
            "allocation_score":assignment.allocation_score if assignment else None,
            "decision_reason":(activity.activity_result or {}).get("reason_context") or (activity.activity_result or {}).get("reason") if activity else None,
            "decision_agent":activity.agent_name if activity else None,
        })
    return output
