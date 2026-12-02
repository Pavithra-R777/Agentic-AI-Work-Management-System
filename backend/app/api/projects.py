from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.models.project import Project
from app.models.employee import Employee
from app.schemas.project import ProjectCreate, ProjectResponse
from app.schemas.project_update import ProjectUpdate
from app.models.task import Task
from app.models.performance import Performance
from app.models.agent_activity import AgentActivity
router = APIRouter(
    prefix="/projects",
    tags=["Projects"]
)


# Add a new project
@router.post("/", response_model=ProjectResponse)
def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db)
):
    if project.manager_id is not None:
        manager = db.query(Employee).filter(
            Employee.id == project.manager_id
        ).first()

        if not manager:
            raise HTTPException(
                status_code=404,
                detail="Manager employee not found"
            )

    new_project = Project(**project.model_dump())

    db.add(new_project)
    db.commit()
    db.refresh(new_project)

    return new_project


# Retrieve all projects
@router.get("/", response_model=list[ProjectResponse])
def get_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).all()
    output = []
    for project in projects:
        task_count = db.query(Task).filter(
            Task.project_id == project.id,
            Task.status.notin_(["Cancelled", "cancelled"])
        ).count()
        completed_count = db.query(Task).filter(
            Task.project_id == project.id,
            Task.status.notin_(["Cancelled", "cancelled"]),
            Task.status.in_(["Completed", "completed"])
        ).count()
        progress = round((completed_count / task_count) * 100, 1) if task_count else 0.0
        output.append({
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "status": "Completed" if task_count and completed_count == task_count else project.status,
            "priority": project.priority,
            "start_date": project.start_date,
            "deadline": project.deadline,
            "manager_id": project.manager_id,
            "task_count": task_count,
            "completed_task_count": completed_count,
            "progress_percent": progress,
        })
    return output


# Retrieve one project using ID
@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: int,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    return project
# Update a project
@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    project_data: ProjectUpdate,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    update_data = project_data.model_dump(exclude_unset=True)

    if "manager_id" in update_data and update_data["manager_id"] is not None:
        manager = db.query(Employee).filter(
            Employee.id == update_data["manager_id"]
        ).first()

        if not manager:
            raise HTTPException(
                status_code=404,
                detail="Manager employee not found"
            )

    for key, value in update_data.items():
        setattr(project, key, value)

    db.commit()
    db.refresh(project)

    return project
# Delete a project
@router.delete("/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found"
        )

    related_task = db.query(Task).filter(
        Task.project_id == project_id
    ).first()

    related_performance = db.query(Performance).filter(
        Performance.project_id == project_id
    ).first()

    related_activity = db.query(AgentActivity).filter(
        AgentActivity.project_id == project_id
    ).first()

    if related_task or related_performance or related_activity:
        raise HTTPException(
            status_code=409,
            detail="Cannot delete project because related records exist"
        )

    db.delete(project)
    db.commit()

    return {
        "message": "Project deleted successfully",
        "project_id": project_id
    }