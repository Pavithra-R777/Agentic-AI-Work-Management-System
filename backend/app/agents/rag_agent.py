import os
from pathlib import Path
from typing import List

from sqlalchemy.orm import Session
from sentence_transformers import SentenceTransformer

from app.models.knowledge_document import KnowledgeDocument
from app.models.knowledge_document_chunk import KnowledgeDocumentChunk


class RAGAgent:
    """
    RAG Agent responsible for:

    1. Extracting text from uploaded documents
    2. Splitting documents into overlapping chunks
    3. Generating vector embeddings
    4. Storing document content and chunks in PostgreSQL
    """

    EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION = 384

    CHUNK_SIZE = 800
    CHUNK_OVERLAP = 150
    MIN_SIMILARITY = 0.25

    def __init__(self, db: Session):
        self.db = db

        # Load the embedding model once for this agent instance.
        self.embedding_model = SentenceTransformer(
            self.EMBEDDING_MODEL_NAME
        )

    # ---------------------------------------------------------
    # TEXT EXTRACTION
    # ---------------------------------------------------------

    def extract_text(self, file_path: str, file_type: str) -> str:
        """
        Extract text from supported document formats.
        """

        file_type = file_type.lower().replace(".", "")

        if file_type in ["txt", "md"]:
            return self._extract_text_file(file_path)

        if file_type == "pdf":
            return self._extract_pdf(file_path)

        if file_type in ["docx"]:
            return self._extract_docx(file_path)

        raise ValueError(
            f"Unsupported document type: {file_type}"
        )

    def _extract_text_file(self, file_path: str) -> str:
        """
        Extract text from TXT or Markdown files.
        """

        with open(
            file_path,
            "r",
            encoding="utf-8",
            errors="ignore"
        ) as file:
            return file.read()

    def _extract_pdf(self, file_path: str) -> str:
        """
        Extract text from PDF files.
        """

        try:
            from pypdf import PdfReader
        except ImportError:
            raise ImportError(
                "pypdf is required for PDF processing. "
                "Install it using: pip install pypdf"
            )

        reader = PdfReader(file_path)

        pages = []

        for page in reader.pages:
            text = page.extract_text()

            if text:
                pages.append(text)

        return "\n\n".join(pages)

    def _extract_docx(self, file_path: str) -> str:
        """
        Extract text from DOCX files.
        """

        try:
            from docx import Document
        except ImportError:
            raise ImportError(
                "python-docx is required for DOCX processing. "
                "Install it using: pip install python-docx"
            )

        document = Document(file_path)

        paragraphs = []

        for paragraph in document.paragraphs:
            text = paragraph.text.strip()

            if text:
                paragraphs.append(text)

        return "\n\n".join(paragraphs)

    # ---------------------------------------------------------
    # TEXT CLEANING
    # ---------------------------------------------------------

    def clean_text(self, text: str) -> str:
        """
        Basic text normalization before chunking.
        """

        if not text:
            return ""

        text = text.replace("\r\n", "\n")
        text = text.replace("\r", "\n")

        lines = []

        for line in text.split("\n"):
            line = " ".join(line.split())

            if line:
                lines.append(line)

        return "\n".join(lines)

    # ---------------------------------------------------------
    # CHUNKING
    # ---------------------------------------------------------

    def create_chunks(self, text: str) -> List[str]:
        """
        Split text into overlapping character-based chunks.

        Chunk overlap helps preserve context between neighbouring
        chunks during retrieval.
        """

        if not text:
            return []

        chunks = []

        start = 0
        text_length = len(text)

        while start < text_length:

            end = min(
                start + self.CHUNK_SIZE,
                text_length
            )

            chunk = text[start:end].strip()

            if chunk:
                chunks.append(chunk)

            if end >= text_length:
                break

            start = end - self.CHUNK_OVERLAP

        return chunks

    # ---------------------------------------------------------
    # EMBEDDINGS
    # ---------------------------------------------------------

    def generate_embeddings(
        self,
        chunks: List[str]
    ) -> List[List[float]]:
        """
        Generate 384-dimensional embeddings using
        all-MiniLM-L6-v2.
        """

        if not chunks:
            return []

        embeddings = self.embedding_model.encode(
            chunks,
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        return embeddings.tolist()

        # ---------------------------------------------------------
    # VECTOR RETRIEVAL
    # ---------------------------------------------------------

    def retrieve_relevant_chunks(
        self,
        query: str,
        document_id: int = None,
        top_k: int = 5
    ) -> List[dict]:
        """
        Retrieve the most relevant document chunks using
        pgvector cosine similarity.
        """

        if not query or not query.strip():
            raise ValueError(
                "Search query cannot be empty."
            )

        if top_k < 1:
            raise ValueError(
                "top_k must be at least 1."
            )

        # Generate embedding for the user's query
        query_embedding = self.embedding_model.encode(
            query,
            convert_to_numpy=True,
            normalize_embeddings=True
        ).tolist()

        # Calculate cosine distance using pgvector
        similarity_distance = (
            KnowledgeDocumentChunk.embedding.cosine_distance(
                query_embedding
            )
        )

        query_builder = self.db.query(
            KnowledgeDocumentChunk,
            similarity_distance.label("distance")
        )

        # Restrict search to a specific document when requested
        if document_id is not None:
            query_builder = query_builder.filter(
                KnowledgeDocumentChunk.document_id == document_id
            )

        results = (
            query_builder
            .order_by(similarity_distance)
            .limit(top_k)
            .all()
        )

        retrieved_chunks = []

        for chunk, distance in results:

            similarity = 1 - float(distance)

            if similarity < self.MIN_SIMILARITY:
                continue

            retrieved_chunks.append({
                "chunk_id": chunk.id,
                "document_id": chunk.document_id,
                "chunk_index": chunk.chunk_index,
                "chunk_text": chunk.chunk_text,
                "similarity_score": round(
                    similarity,
                    6
                )
            })

        return retrieved_chunks

    # ---------------------------------------------------------
    # DATABASE STORAGE
    # ---------------------------------------------------------

    def store_chunks(
        self,
        document_id: int,
        chunks: List[str],
        embeddings: List[List[float]]
    ) -> int:
        """
        Store document chunks and their embeddings.
        """

        if len(chunks) != len(embeddings):
            raise ValueError(
                "Number of chunks and embeddings must be identical."
            )

        # Remove previously stored chunks if the document
        # is being processed again.
        self.db.query(
            KnowledgeDocumentChunk
        ).filter(
            KnowledgeDocumentChunk.document_id == document_id
        ).delete(
            synchronize_session=False
        )

        for index, (chunk, embedding) in enumerate(
            zip(chunks, embeddings)
        ):

            chunk_record = KnowledgeDocumentChunk(
                document_id=document_id,
                chunk_index=index,
                chunk_text=chunk,
                embedding=embedding,
                chunk_metadata={
                    "chunk_size": len(chunk),
                    "embedding_model": self.EMBEDDING_MODEL_NAME,
                    "embedding_dimension": self.EMBEDDING_DIMENSION
                }
            )

            self.db.add(chunk_record)

        self.db.commit()

        return len(chunks)

    # ---------------------------------------------------------
    # COMPLETE DOCUMENT PROCESSING
    # ---------------------------------------------------------

    def process_document(
        self,
        document_id: int,
        file_path: str,
        file_type: str
    ) -> dict:
        """
        Complete RAG ingestion pipeline for one document.
        """

        document = self.db.query(
            KnowledgeDocument
        ).filter(
            KnowledgeDocument.id == document_id
        ).first()

        if not document:
            raise ValueError(
                f"Knowledge document {document_id} not found."
            )

        try:
            document.processing_status = "Processing"
            self.db.commit()

            # 1. Extract
            raw_text = self.extract_text(
                file_path,
                file_type
            )

            # 2. Clean
            cleaned_text = self.clean_text(
                raw_text
            )

            if not cleaned_text:
                raise ValueError(
                    "No readable text was extracted from the document."
                )

            # 3. Store extracted document text
            document.document_content = cleaned_text

            # 4. Chunk
            chunks = self.create_chunks(
                cleaned_text
            )

            if not chunks:
                raise ValueError(
                    "Document could not be divided into chunks."
                )

            # 5. Generate embeddings
            embeddings = self.generate_embeddings(
                chunks
            )

            # 6. Store chunks + embeddings
            chunk_count = self.store_chunks(
                document_id=document_id,
                chunks=chunks,
                embeddings=embeddings
            )

            # 7. Update document status
            document.processing_status = "Completed"

            document.document_metadata = {
                "chunk_count": chunk_count,
                "embedding_model": self.EMBEDDING_MODEL_NAME,
                "embedding_dimension": self.EMBEDDING_DIMENSION,
                "chunk_size": self.CHUNK_SIZE,
                "chunk_overlap": self.CHUNK_OVERLAP,
                "character_count": len(cleaned_text)
            }

            self.db.commit()

            return {
                "document_id": document_id,
                "processing_status": "Completed",
                "character_count": len(cleaned_text),
                "chunk_count": chunk_count,
                "embedding_model": self.EMBEDDING_MODEL_NAME,
                "embedding_dimension": self.EMBEDDING_DIMENSION
            }

        except Exception as e:

            self.db.rollback()

            document = self.db.query(
                KnowledgeDocument
            ).filter(
                KnowledgeDocument.id == document_id
            ).first()

            if document:
                document.processing_status = "Failed"
                document.document_metadata = {
                    "error": str(e)
                }

                self.db.commit()

            raise