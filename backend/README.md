# Agentic AI Work Management System - Backend

## Technology Stack

- Python 3.13
- FastAPI
- PostgreSQL
- SQLAlchemy
- psycopg
- pgvector
- scikit-learn
- SHAP
- LangGraph
- sentence-transformers

## Project Location

backend/

## Run the Backend

Create and activate a Python virtual environment.

Install dependencies:

pip install -r requirements.txt

Create a `.env` file using `.env.example` as a reference.

Start the FastAPI server:

uvicorn app.main:app --reload

## API Documentation

Once the server is running:

http://127.0.0.1:8000/docs

## Main API Modules

Employees:
`/employees/`

Projects:
`/projects/`

Tasks:
`/tasks/`

Task Assignments:
`/task-assignments/`

Task Allocation Agent:
`/agents/task-allocation/`

Monitoring Agent:
`/agents/monitoring/`

Performance Agent:
`/agents/performance/`

Progress Monitoring:
`/agents/progress-monitoring/`

RAG:
`/agents/rag/`

RAG + LLM:
`/agents/rag-llm/`

LangGraph:
`/agents/langgraph/run`

Action Executor:
`/agents/action-executor/`

Agent Activities:
`/agent-activities/`

Notifications:
`/notifications/`

Reports:
`/reports/summary`

Knowledge Centre:
`/knowledge-centre/`

Health:
`/health`

Database Health:
`/db-health`

## Frontend Integration

The React frontend should communicate with the FastAPI backend using the backend base URL.

Development:

http://127.0.0.1:8000

The frontend should keep the API base URL in an environment variable rather than hard-coding it throughout the application.

Example:

VITE_API_BASE_URL=http://127.0.0.1:8000

## Important

Do not commit `.env`.

Do not commit API keys, passwords, or database credentials.

The Swagger documentation at `/docs` is the current API reference.