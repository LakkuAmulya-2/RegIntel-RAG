from __future__ import annotations

from typing import Iterable, List

from sqlalchemy.orm import Session

from src.utils.database import ChunkModel, DocumentModel, SessionLocal
from src.utils.types import ChunkRecord


class DocumentRepository:
    def save_document(self, filename: str, source: str, chunks: Iterable[ChunkRecord]) -> int:
        with SessionLocal() as session:
            document = DocumentModel(filename=filename, source=source)
            session.add(document)
            session.flush()
            saved_chunks: list[ChunkRecord] = []
            for chunk in chunks:
                row = ChunkModel(
                    document_id=document.id,
                    text=chunk.text,
                    chunk_metadata=chunk.metadata,
                )
                session.add(row)
                session.flush()
                metadata = dict(chunk.metadata)
                metadata["chunk_id"] = str(row.id)
                metadata["document_id"] = document.id
                saved_chunks.append(ChunkRecord(text=chunk.text, metadata=metadata, chunk_id=str(row.id)))
            session.commit()
            document_id = document.id
        return document_id

    def get_chunks_for_document(self, document_id: int) -> List[ChunkRecord]:
        with SessionLocal() as session:
            rows = session.query(ChunkModel).filter(ChunkModel.document_id == document_id).all()
            return [
                ChunkRecord(
                    text=row.text,
                    metadata={**row.chunk_metadata, "chunk_id": str(row.id), "document_id": document_id},
                    chunk_id=str(row.id),
                )
                for row in rows
            ]

    def list_chunks(self) -> List[ChunkRecord]:
        with SessionLocal() as session:
            rows = session.query(ChunkModel).all()
            return [
                ChunkRecord(
                    text=row.text,
                    metadata={**row.chunk_metadata, "chunk_id": str(row.id), "document_id": row.document_id},
                    chunk_id=str(row.id),
                )
                for row in rows
            ]

    def document_exists(self, filename: str) -> bool:
        with SessionLocal() as session:
            return session.query(DocumentModel).filter(DocumentModel.filename == filename).first() is not None

    def count_documents(self) -> int:
        with SessionLocal() as session:
            return session.query(DocumentModel).count()
