from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.database import get_db
from app.models.knowledge_document import KnowledgeDocument
from app.models.knowledge_document_chunk import KnowledgeDocumentChunk

router = APIRouter(
    prefix="/knowledge-centre",
    tags=["Knowledge Centre"]
)


@router.get("/documents")
def get_knowledge_documents(db: Session = Depends(get_db)):
    """
    Get all documents available in the Knowledge Centre.
    """

    documents = (
        db.query(KnowledgeDocument)
        .order_by(KnowledgeDocument.id.desc())
        .all()
    )

    result = []

    for document in documents:
        document_data = {}

        for key, value in document.__dict__.items():
            if not key.startswith("_"):
                document_data[key] = value

        chunk_count = (
            db.query(func.count(KnowledgeDocumentChunk.id))
            .filter(
                KnowledgeDocumentChunk.document_id == document.id
            )
            .scalar()
            or 0
        )

        document_data["chunk_count"] = chunk_count

        result.append(document_data)

    return {
        "total_documents": len(result),
        "documents": result
    }


@router.get("/summary")
def get_knowledge_centre_summary(db: Session = Depends(get_db)):
    """
    Get an overview of the Knowledge Centre.
    """

    total_documents = (
        db.query(func.count(KnowledgeDocument.id))
        .scalar()
        or 0
    )

    total_chunks = (
        db.query(func.count(KnowledgeDocumentChunk.id))
        .scalar()
        or 0
    )

    return {
        "knowledge_centre": "Agentic AI Knowledge Centre",
        "total_documents": total_documents,
        "total_chunks": total_chunks,
        "rag_status": "Active"
    }