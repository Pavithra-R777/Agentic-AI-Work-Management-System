from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.agents.rag_agent import RAGAgent
from app.agents.llm_agent import LLMAgent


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

        rag_agent = RAGAgent(db)

        retrieved_chunks = rag_agent.retrieve_relevant_chunks(
            query=request.query,
            document_id=request.document_id,
            top_k=request.top_k
        )

        if not retrieved_chunks:
            return {
                "query": request.query,
                "document_id": request.document_id,
                "top_k": request.top_k,
                "status": "no_relevant_information",
                "retrieved_chunks": [],
                "response": "No relevant information was found in the local knowledge base.",
                "model": None
            }

        context = "\n\n".join(
            f"[Chunk {chunk['chunk_index']}]\n{chunk['chunk_text']}"
            for chunk in retrieved_chunks
        )

        llm_agent = LLMAgent(timeout_ms=60000)
        response = llm_agent.generate_response(
            query=request.query,
            context=context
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
            "grounding": "Response generated from retrieved local knowledge-base chunks."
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
