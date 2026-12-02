import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.database.database import Base, engine
from app.models.employee import Employee
from app.models.project import Project
from app.models.task import Task
from app.models.task_assignment import TaskAssignment
from app.models.agent_activity import AgentActivity
from app.models.notification import Notification
from app.models.performance import Performance
from app.models.knowledge_document import KnowledgeDocument
from app.models.knowledge_document_chunk import KnowledgeDocumentChunk
from app.models.auth_user import AuthUser
from app.models.employee_leave import EmployeeLeave
from app.api.employees import router as employee_router
from app.api.projects import router as project_router
from app.api.tasks import router as task_router
from app.api.task_assignments import router as task_assignment_router
from app.api.task_allocation import router as task_allocation_router
from app.api.monitoring import router as monitoring_router
from app.api.performance import router as performance_router
from app.api import progress_monitoring
from app.api import rag
from app.api import llm
from app.api import rag_llm
from app.api import langgraph
from app.api.action_executor import router as action_executor_router
from app.api import agent_activity
from app.api import notifications
from app.api import reports
from app.api import knowledge_centre
from app.api import auth
from app.api import employee_leaves
from app.api import autonomous
from app.api import task_progress
from app.api import agent_decisions
from app.api import work_tasks
from app.autonomous_scheduler import autonomous_loop
from app.agents.llm_agent import LLMAgent

Base.metadata.create_all(bind=engine)

# Lightweight schema upgrades for existing local PostgreSQL databases.
with engine.begin() as connection:
    connection.execute(text("ALTER TABLE tasks ADD COLUMN IF NOT EXISTS progress_percent DOUBLE PRECISION DEFAULT 0"))
    connection.execute(text("ALTER TABLE tasks ADD COLUMN IF NOT EXISTS last_progress_at TIMESTAMPTZ"))
    connection.execute(text("ALTER TABLE tasks ALTER COLUMN deadline TYPE TIMESTAMP WITHOUT TIME ZONE USING deadline::timestamp"))
    connection.execute(text("ALTER TABLE employees ADD COLUMN IF NOT EXISTS employment_status VARCHAR(30) DEFAULT 'Active'"))

@asynccontextmanager
async def lifespan(app: FastAPI):
    monitor_task = asyncio.create_task(autonomous_loop())
    yield
    monitor_task.cancel()
    try:
        await monitor_task
    except asyncio.CancelledError:
        pass

app = FastAPI(
    lifespan=lifespan,
    title="Agentic AI Work Management System",
    description="Autonomous multi-agent work management platform",
    version="1.2.0"
)

app.include_router(employee_router)
app.include_router(project_router)
app.include_router(task_router)
app.include_router(task_assignment_router)
app.include_router(task_allocation_router)
app.include_router(monitoring_router)
app.include_router(performance_router)
app.include_router(progress_monitoring.router)
app.include_router(rag.router)
app.include_router(llm.router)
app.include_router(rag_llm.router)
app.include_router(langgraph.router)
app.include_router(action_executor_router)
app.include_router(agent_activity.router)
app.include_router(notifications.router)
app.include_router(reports.router)
app.include_router(knowledge_centre.router)
app.include_router(auth.router)
app.include_router(employee_leaves.router)
app.include_router(autonomous.router)
app.include_router(task_progress.router)
app.include_router(agent_decisions.router)
app.include_router(work_tasks.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {
        "message": "Agentic AI Work Management Backend is Running!",
        "version": "1.1.0",
        "llm_provider": "Ollama (local)",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/db-health")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"database": "connected"}
    except Exception as e:
        return {"database": "disconnected", "error": str(e)}


@app.get("/system-status")
def system_status():
    db_status = "connected"
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        db_status = "disconnected"

    llm_status = LLMAgent(timeout_ms=5000).health_check()

    return {
        "backend": "healthy",
        "database": db_status,
        "local_llm": llm_status,
        "agents": {
            "task_allocation": "ready",
            "monitoring": "ready",
            "progress_monitoring": "ready",
            "performance": "ready",
            "rag": "ready",
            "decision": "ready",
            "action_executor": "ready",
            "langgraph": "ready",
            "autonomous_monitor": "running",
            "calendar_availability": "ready",
        },
    }
