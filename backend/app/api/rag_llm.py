from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.agents.rag_agent import RAGAgent
from app.agents.llm_agent import LLMAgent
from app.models.agent_activity import AgentActivity
from app.models.task import Task
from app.models.employee import Employee


router = APIRouter(
    prefix="/agents/rag-llm",
    tags=["RAG + Local LLM"]
)


class RAGLLMRequest(BaseModel):
    query: str
    document_id: int | None = None
    top_k: int = 5


@router.get("/status")
def local_llm_status():
    """Return local Ollama/model status without generating text."""
    return LLMAgent(timeout_ms=5000).health_check()


@router.post("/query")
def rag_llm_query(
    request: RAGLLMRequest,
    db: Session = Depends(get_db)
):
    try:
        if request.top_k < 1 or request.top_k > 20:
            raise ValueError("top_k must be between 1 and 20.")

        lowered_query = request.query.lower()
        action_words = ["allocate ", "assign ", "reassign ", "move task", "execute "]
        if any(word in lowered_query for word in action_words) and not any(
            phrase in lowered_query for phrase in ["why was", "why did", "explain", "reason"]
        ):
            return {
                "query": request.query,
                "document_id": request.document_id,
                "top_k": request.top_k,
                "status": "explain_only",
                "retrieved_chunks": [],
                "response": "RAG is a knowledge and explanation agent. It does not allocate or reassign tasks. Use the Task Allocation workflow to perform an assignment, or ask why an existing allocation was made.",
                "model": None,
                "grounding": "No action was executed."
            }

        rag_agent = RAGAgent(db)

        retrieved_chunks = rag_agent.retrieve_relevant_chunks(
            query=request.query,
            document_id=request.document_id,
            top_k=request.top_k
        )

        decision_activities = (
            db.query(AgentActivity)
            .filter(AgentActivity.activity_type.in_([
                "task_allocation",
                "task_reallocation",
                "autonomous_reallocation",
                "risk_analysis",
                "reallocation_failed",
                "manual_reassignment",
            ]))
            .order_by(AgentActivity.created_at.desc())
            .limit(20)
            .all()
        )

        decision_context = "\n\n".join(
            f"[Decision Log {activity.id}] {activity.agent_name} | {activity.activity_type} | "
            f"{activity.description} | result={activity.activity_result}"
            for activity in decision_activities
        )

        kb_context = "\n\n".join(
            f"[Chunk {chunk['chunk_index']}]\n{chunk['chunk_text']}"
            for chunk in retrieved_chunks
        )

        context_parts = []
        if kb_context:
            context_parts.append("LOCAL KNOWLEDGE BASE:\n" + kb_context)
        if decision_context:
            context_parts.append("AUTONOMOUS DECISION HISTORY:\n" + decision_context)

        if not context_parts:
            return {
                "query": request.query,
                "document_id": request.document_id,
                "top_k": request.top_k,
                "status": "no_relevant_information",
                "retrieved_chunks": [],
                "response": "No relevant information was found in the local knowledge base or autonomous decision history.",
                "model": None
            }

        context = "\n\n".join(context_parts)

        llm_agent = LLMAgent(timeout_ms=60000)
        grounded_instruction = (
            "Answer only from the supplied context. Do not invent chunk numbers, "
            "employee names, scores, decisions, or citations. If the context does not "
            "contain the answer, say that the relevant decision was not found. "
            "RAG explains existing information; it must not perform actions."
        )
        response = llm_agent.generate_response(
            query=request.query,
            context=grounded_instruction + "\n\n" + context
        )

        return {
            "query": request.query,
            "document_id": request.document_id,
            "top_k": request.top_k,
            "status": "local_llm_success",
            "retrieved_chunks": retrieved_chunks,
            "response": response,
            "model": llm_agent.MODEL_NAME,
            "llm_provider": "Ollama (local)",
            "grounding": "Response generated from local knowledge-base chunks and stored autonomous decision history."
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"RAG + local LLM query failed: {str(e)}"
        )
