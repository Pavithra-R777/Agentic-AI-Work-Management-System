from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.agents.rag_agent import RAGAgent
from app.models.knowledge_document import KnowledgeDocument


router = APIRouter(
    prefix="/agents/rag",
    tags=["RAG Agent"]
)


@router.post("/process/{document_id}")
def process_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """
    Process an existing knowledge document through the RAG pipeline.
    """

    agent = RAGAgent(db)

    try:
        document = (
            db.query(KnowledgeDocument)
            .filter(KnowledgeDocument.id == document_id)
            .first()
        )

        if not document:
            raise HTTPException(
                status_code=404,
                detail=f"Knowledge document {document_id} not found."
            )

        if not document.file_path:
            raise HTTPException(
                status_code=400,
                detail="Document does not have a stored file path."
            )

        result = agent.process_document(
            document_id=document_id,
            file_path=document.file_path,
            file_type=document.file_type or ""
        )

        return result

    except HTTPException:
        raise

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"RAG document processing failed: {str(e)}"
        )


@router.get("/retrieve")
def retrieve_chunks(
    query: str,
    document_id: int = None,
    top_k: int = 5,
    db: Session = Depends(get_db)
):
    """
    Retrieve the most relevant document chunks using
    pgvector cosine similarity.
    """

    agent = RAGAgent(db)

    try:
        results = agent.retrieve_relevant_chunks(
            query=query,
            document_id=document_id,
            top_k=top_k
        )

        return {
            "query": query,
            "document_id": document_id,
            "top_k": top_k,
            "results": results
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"RAG retrieval failed: {str(e)}"
        )