import os
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.agents.rag_agent import RAGAgent
from app.models.knowledge_document import KnowledgeDocument


router = APIRouter(
    prefix="/agents/rag",
    tags=["RAG Agent"]
)

BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_TYPES = {
    ".txt": "txt",
    ".md": "md",
    ".pdf": "pdf",
    ".docx": "docx",
}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload a supported document and register it in the Knowledge Centre."""
    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Supported file types are TXT, MD, PDF and DOCX."
        )

    content = await file.read()

    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File is too large. Maximum size is 10 MB."
        )

    safe_name = f"{uuid4().hex}{extension}"
    stored_path = UPLOAD_DIR / safe_name

    try:
        stored_path.write_bytes(content)

        document = KnowledgeDocument(
            filename=safe_name,
            original_filename=file.filename,
            file_type=ALLOWED_TYPES[extension],
            file_path=str(stored_path),
            processing_status="Pending",
            document_metadata={
                "size_bytes": len(content),
                "content_type": file.content_type,
            },
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        return {
            "message": "Document uploaded successfully.",
            "document_id": document.id,
            "filename": document.original_filename,
            "file_type": document.file_type,
            "processing_status": document.processing_status,
        }

    except Exception as exc:
        db.rollback()
        if stored_path.exists():
            stored_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=f"Document upload failed: {str(exc)}"
        )


@router.post("/process/{document_id}")
def process_document(
    document_id: int,
    db: Session = Depends(get_db)
):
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

        return agent.process_document(
            document_id=document_id,
            file_path=document.file_path,
            file_type=document.file_type or ""
        )

    except HTTPException:
        raise

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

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
    agent = RAGAgent(db)

    try:
        if top_k < 1 or top_k > 20:
            raise ValueError("top_k must be between 1 and 20.")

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
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"RAG retrieval failed: {str(e)}"
        )
