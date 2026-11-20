from sqlalchemy import Column, Integer, String, Text, DateTime, JSON
from sqlalchemy.sql import func
from app.database.database import Base


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(Integer, primary_key=True, index=True)

    filename = Column(String(255), nullable=False)

    original_filename = Column(String(255), nullable=True)

    file_type = Column(String(50), nullable=True)

    file_path = Column(String(500), nullable=True)

    document_content = Column(Text, nullable=True)

    document_metadata = Column(JSON, nullable=True)

    processing_status = Column(
        String(50),
        default="Pending"
    )

    uploaded_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        onupdate=func.now()
    )