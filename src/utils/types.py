from __future__ import annotations

from typing import Any, Dict, List, Optional


DocumentMetadata = Dict[str, Any]


class ChunkRecord:
    def __init__(self, text: str, metadata: DocumentMetadata, chunk_id: str | None = None) -> None:
        self.text = text
        self.metadata = metadata
        self.chunk_id = chunk_id or metadata.get("chunk_id")

    def stable_id(self) -> str:
        if self.chunk_id:
            return str(self.chunk_id)
        return str(hash((self.text, tuple(sorted(self.metadata.items())))))


class RetrievalResult:
    def __init__(self, content: str, score: float, metadata: DocumentMetadata) -> None:
        self.content = content
        self.score = score
        self.metadata = metadata

    @property
    def context_text(self) -> str:
        """Return parent context when available (parent-child retrieval)."""
        parent = self.metadata.get("parent_text")
        if parent and parent != self.content:
            return f"{parent}\n\n[Matched excerpt]\n{self.content}"
        return self.content


class QueryResponse:
    def __init__(self, answer: str, citations: List[Dict[str, str]], query: str) -> None:
        self.answer = answer
        self.citations = citations
        self.query = query
