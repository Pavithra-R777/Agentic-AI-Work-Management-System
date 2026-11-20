from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.agents.rag_agent import RAGAgent
from app.agents.llm_agent import LLMAgent


router = APIRouter(
    prefix="/agents/rag-llm",
    tags=["RAG + LLM"]
)


class RAGLLMRequest(BaseModel):
    query: str
    document_id: int | None = None
    top_k: int = 5


@router.post("/query")
def rag_llm_query(
    request: RAGLLMRequest,
    db: Session = Depends(get_db)
):
    try:
        # ---------------------------------------------------------
        # STEP 1: Retrieve relevant information from local RAG
        # ---------------------------------------------------------
        rag_agent = RAGAgent(db)

        retrieved_chunks = rag_agent.retrieve_relevant_chunks(
            query=request.query,
            document_id=request.document_id,
            top_k=request.top_k
        )

        # ---------------------------------------------------------
        # STEP 2: No relevant information found
        # ---------------------------------------------------------
        if not retrieved_chunks:
            return {
                "query": request.query,
                "document_id": request.document_id,
                "top_k": request.top_k,
                "status": "no_relevant_information",
                "retrieved_chunks": [],
                "response": (
                    "No relevant information was found "
                    "in the local knowledge base."
                ),
                "model": None
            }

        # ---------------------------------------------------------
        # STEP 3: Build context from retrieved RAG chunks
        # ---------------------------------------------------------
        context_parts = []

        for chunk in retrieved_chunks:
            context_parts.append(
                f"[Chunk {chunk['chunk_index']}]\n"
                f"{chunk['chunk_text']}"
            )

        context = "\n\n".join(context_parts)

        # ---------------------------------------------------------
        # STEP 4: Try Gemini LLM
        # ---------------------------------------------------------
        try:
            llm_agent = LLMAgent()

            response = llm_agent.generate_response(
                query=request.query,
                context=context
            )

            # Gemini successful
            return {
                "query": request.query,
                "document_id": request.document_id,
                "top_k": request.top_k,
                "status": "llm_success",
                "retrieved_chunks": retrieved_chunks,
                "response": response,
                "model": llm_agent.MODEL_NAME
            }

        # ---------------------------------------------------------
        # STEP 5: Gemini unavailable → OFFLINE RAG FALLBACK
        # ---------------------------------------------------------
        except Exception as e:
            error_message = str(e)

            if (
                "503" in error_message
                or "UNAVAILABLE" in error_message
                or "504" in error_message
                or "DEADLINE_EXCEEDED" in error_message
                or "timeout" in error_message.lower()
                or "timed out" in error_message.lower()
            ):
                return {
                    "query": request.query,
                    "document_id": request.document_id,
                    "top_k": request.top_k,
                    "status": "offline_rag_fallback",
                    "retrieved_chunks": retrieved_chunks,
                    "response": (
                        "Gemini is currently unavailable. "
                        "The following information was retrieved "
                        "from the local RAG knowledge base."
                    ),
                    "model": None
                }

            # Unexpected LLM error
            raise

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"RAG + LLM query failed: {str(e)}"
        )