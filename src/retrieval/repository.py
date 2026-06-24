from __future__ import annotations

from typing import Iterable, List

from src.retrieval.bm25_search import BM25Retriever
from src.retrieval.vector_search import VectorRetriever
from src.reranking.fusion import ReciprocalRankFusion
from src.settings import settings
from src.utils.types import ChunkRecord, RetrievalResult


class RetrievalRepository:
    def __init__(
        self,
        documents: Iterable[ChunkRecord] | None = None,
    ) -> None:
        self._documents: list[ChunkRecord] = list(documents or [])
        self._fusion = ReciprocalRankFusion()
        self._bm25_retriever = BM25Retriever(self._documents)
        self._vector_retriever = VectorRetriever()
        if self._documents:
            self._vector_retriever.add_documents(self._documents)

    def add_documents(self, documents: Iterable[ChunkRecord]) -> None:
        new_documents = list(documents)
        if not new_documents:
            return
        self._documents.extend(new_documents)
        self._bm25_retriever.add_documents(new_documents)
        self._vector_retriever.add_documents(new_documents)

    def retrieve(self, query: str, top_k: int | None = None) -> List[RetrievalResult]:
        k = top_k or settings.retrieval_top_k
        bm25_results = self._bm25_retriever.retrieve(query, top_k=k)
        vector_results = self._vector_retriever.retrieve(query, top_k=k)
        return self._fusion.fuse([bm25_results, vector_results], top_k=k)

    @property
    def document_count(self) -> int:
        return len(self._documents)

    def vector_count(self) -> int:
        return self._vector_retriever.count()
