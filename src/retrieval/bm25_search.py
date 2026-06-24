from __future__ import annotations

import re
from typing import Iterable, List

from rank_bm25 import BM25Okapi

from src.utils.types import ChunkRecord, RetrievalResult

_TOKEN_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)
_STOPWORDS = {
    "a", "an", "the", "and", "or", "of", "to", "in", "for", "on", "with", "is", "are",
    "was", "were", "be", "by", "at", "from", "as", "that", "this", "it", "its",
}


def tokenize(text: str) -> List[str]:
    tokens = [t.lower() for t in _TOKEN_RE.findall(text)]
    return [t for t in tokens if t not in _STOPWORDS and len(t) > 1]


class BM25Retriever:
    def __init__(self, documents: Iterable[ChunkRecord]) -> None:
        self._records = [r for r in documents if r.metadata.get("chunk_role", "child") == "child"]
        if not self._records:
            self._records = list(documents)
        texts = [tokenize(record.text) for record in self._records]
        self._bm25 = BM25Okapi(texts) if texts else None

    def retrieve(self, query: str, top_k: int = 10) -> List[RetrievalResult]:
        if not self._bm25 or not self._records:
            return []
        tokenized_query = tokenize(query)
        if not tokenized_query:
            return []
        scores = self._bm25.get_scores(tokenized_query)
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        return [
            RetrievalResult(
                content=self._records[idx].text,
                score=float(scores[idx]),
                metadata=dict(self._records[idx].metadata),
            )
            for idx in top_indices
            if scores[idx] > 0 or len(self._records) <= top_k
        ]

    def add_documents(self, documents: Iterable[ChunkRecord]) -> None:
        new_records = [r for r in documents if r.metadata.get("chunk_role", "child") == "child"]
        if not new_records:
            new_records = list(documents)
        self._records.extend(new_records)
        texts = [tokenize(record.text) for record in self._records]
        self._bm25 = BM25Okapi(texts) if texts else None
