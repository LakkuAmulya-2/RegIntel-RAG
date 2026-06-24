from __future__ import annotations

import os
from typing import Iterable, List, Set

# Disable Chroma telemetry before import (avoids posthog compatibility errors)
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.utils import embedding_functions

from src.settings import settings
from src.utils.types import ChunkRecord, RetrievalResult


def _build_embedding_function():
    """Local sentence-transformers embeddings (no HuggingFace API key required)."""
    return embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=settings.embedding_model_name,
        device="cpu",
        normalize_embeddings=True,
    )


class VectorRetriever:
    def __init__(self, documents: Iterable[ChunkRecord] | None = None) -> None:
        self._embedding_fn = _build_embedding_function()
        self._client = self._build_client()
        self._collection = self._client.get_or_create_collection(
            name="regintel_documents",
            embedding_function=self._embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )
        self._indexed_ids: Set[str] = set()
        if self._collection.count() > 0:
            existing = self._collection.get(include=[])
            self._indexed_ids = set(existing.get("ids", []))
        if documents:
            self.add_documents(documents)

    def _build_client(self) -> chromadb.ClientAPI:
        if settings.chroma_host:
            return chromadb.HttpClient(
                host=settings.chroma_host,
                port=settings.chroma_port,
            )
        settings.chroma_db_dir.mkdir(parents=True, exist_ok=True)
        return chromadb.PersistentClient(
            path=str(settings.chroma_db_dir),
            settings=ChromaSettings(
                anonymized_telemetry=False,
                chroma_product_telemetry_impl="src.utils.chroma_noop_telemetry.NoOpTelemetry",
            ),
        )

    def add_documents(self, documents: Iterable[ChunkRecord]) -> None:
        child_records = [r for r in documents if r.metadata.get("chunk_role", "child") == "child"]
        if not child_records:
            child_records = list(documents)

        ids: list[str] = []
        metadatas: list[dict] = []
        texts: list[str] = []

        for record in child_records:
            chunk_id = record.stable_id()
            if chunk_id in self._indexed_ids:
                continue
            ids.append(chunk_id)
            meta = {k: (v if isinstance(v, (str, int, float, bool)) else str(v)) for k, v in record.metadata.items()}
            meta["chunk_id"] = chunk_id
            metadatas.append(meta)
            texts.append(record.text)

        if ids:
            self._collection.upsert(documents=texts, metadatas=metadatas, ids=ids)
            self._indexed_ids.update(ids)

    def retrieve(self, query: str, top_k: int = 10) -> List[RetrievalResult]:
        if self._collection.count() == 0:
            return []
        results = self._collection.query(
            query_texts=[query],
            n_results=min(top_k, self._collection.count()),
        )
        if not results["documents"] or not results["documents"][0]:
            return []
        output: list[RetrievalResult] = []
        for document, metadata, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            similarity = 1.0 - float(distance)
            output.append(
                RetrievalResult(
                    content=document,
                    score=similarity,
                    metadata=metadata or {},
                )
            )
        return sorted(output, key=lambda item: item.score, reverse=True)

    def count(self) -> int:
        return self._collection.count()
