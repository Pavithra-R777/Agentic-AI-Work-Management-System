from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database.database import get_db
from app.models.task import Task
from app.models.task_assignment import TaskAssignment
from app.models.employee import Employee
from app.models.agent_activity import AgentActivity
from app.schemas.task import TaskProgressUpdate
from app.api.tasks import sync_project_status

router=APIRouter(prefix="/tasks",tags=["Task Progress"])

@router.post("/{task_id}/progress")
def update_progress(task_id:int,payload:TaskProgressUpdate,db:Session=Depends(get_db)):
    task=db.query(Task).filter(Task.id==task_id).first()
    if not task: raise HTTPException(404,"Task not found")
    active=None; employee_id=None
    if payload.employee_email:
        emp=db.query(Employee).filter(func.lower(Employee.email)==payload.employee_email.strip().lower()).first()
        if not emp: raise HTTPException(404,"Employee not found for this email")
        active=db.query(TaskAssignment).filter(TaskAssignment.task_id==task_id,TaskAssignment.employee_id==emp.id,TaskAssignment.assignment_status.in_(["Assigned","In Progress"])).first()
        if not active: raise HTTPException(403,"You are not the active assignee for this task")
        employee_id=emp.id
    task.progress_percent=payload.progress_percent
    if payload.actual_hours is not None: task.actual_hours=payload.actual_hours
    task.last_progress_at=func.now()
    if payload.progress_percent>=100:
        task.status="Completed"
        if active: active.assignment_status="Completed"
    elif payload.progress_percent>0:
        task.status="In Progress"
        if active: active.assignment_status="In Progress"
    db.add(AgentActivity(agent_name="Progress Monitoring Agent",activity_type="progress_update",description=f"Task '{task.title}' progress updated to {payload.progress_percent:.0f}%",task_id=task.id,employee_id=employee_id,project_id=task.project_id,activity_result={"progress_percent":payload.progress_percent,"actual_hours":task.actual_hours},status="Completed"))
    sync_project_status(db, task.project_id)
    db.commit()
    return {"task_id":task.id,"progress_percent":task.progress_percent,"status":task.status,"last_progress_at":task.last_progress_at}
