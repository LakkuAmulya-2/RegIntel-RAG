from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.retrieval.bm25_search import BM25Retriever
from src.retrieval.repository import RetrievalRepository
from src.retrieval.vector_search import VectorRetriever
from src.reranking.flashrank import FlashRank
from src.utils.database import init_db
from src.utils.types import ChunkRecord, RetrievalResult

API_HEADERS = {"x-api-key": "test-admin-key"}


class _MemoryVectorRetriever:
    def __init__(self, documents=None):
        self._docs: list[ChunkRecord] = list(documents or [])

    def add_documents(self, documents):
        self._docs.extend(list(documents))

    def retrieve(self, query: str, top_k: int = 10):
        results = []
        for doc in self._docs:
            if doc.metadata.get("chunk_role", "child") != "child":
                continue
            score = 1.0 if any(token in doc.text.lower() for token in query.lower().split()) else 0.1
            results.append(RetrievalResult(content=doc.text, score=score, metadata=dict(doc.metadata)))
        return sorted(results, key=lambda r: r.score, reverse=True)[:top_k]

    def count(self):
        return len(self._docs)


class _PassthroughFlashRank:
    def rerank(self, documents, query: str, top_k: int = 8):
        return sorted(documents, key=lambda item: item.score, reverse=True)[:top_k]


@pytest.fixture(autouse=True)
def setup_env(tmp_path: Path, monkeypatch):
    init_db()

    class MockGroq:
        def generate(self, prompt: str):
            if "Rewritten query" in prompt or "Rewritten query:" in prompt:
                return "rewritten regulatory compliance query", {"prompt_tokens": 10, "completion_tokens": 5}
            if "Expanded query" in prompt:
                return "expanded regulatory compliance policy query", {"prompt_tokens": 10, "completion_tokens": 5}
            return "Mock answer: This is grounded [doc1:1].", {"prompt_tokens": 10, "completion_tokens": 15}

    class MockGemini:
        def evaluate(self, prompt: str):
            return {
                "evaluation": json.dumps(
                    {"grounded": True, "citations": True, "confidence": 0.95, "note": "ok"}
                )
            }

    import importlib

    import src.llm.clients as llm_clients

    app_module = importlib.import_module("src.api.app")
    import src.retrieval.repository as retrieval_repo_module

    monkeypatch.setattr(llm_clients, "GroqClient", lambda: MockGroq())
    monkeypatch.setattr(llm_clients, "GeminiClient", lambda: MockGemini())
    monkeypatch.setattr(app_module, "GroqClient", lambda: MockGroq())
    monkeypatch.setattr(app_module, "GeminiClient", lambda: MockGemini())
    monkeypatch.setattr(app_module, "FlashRank", _PassthroughFlashRank)
    monkeypatch.setattr(retrieval_repo_module, "VectorRetriever", _MemoryVectorRetriever)

    fastapi_app = app_module.app
    fastapi_app.state.document_repository = None
    fastapi_app.state.retrieval_repository = None
    fastapi_app.state.graph_flow = None
    fastapi_app.state.cache = None

    import asyncio

    asyncio.run(app_module.startup_event())
    yield


def test_upload_and_query(tmp_path: Path):
    import importlib

    app = importlib.import_module("src.api.app").app

    client = TestClient(app)
    file_path = tmp_path / "sample.txt"
    file_path.write_text("Regulation text line one.\nRegulation text line two.")

    with file_path.open("rb") as fh:
        response = client.post(
            "/documents/upload",
            files={"file": ("sample_e2e.txt", fh, "text/plain")},
            headers=API_HEADERS,
        )
    assert response.status_code == 200
    data = response.json()
    assert data["ingested_chunks"] > 0

    qresp = client.post("/query", json={"query": "What does the regulation say?"}, headers=API_HEADERS)
    assert qresp.status_code == 200
    payload = qresp.json()
    assert payload["answer"]
    assert "citations" in payload

    qresp2 = client.post("/query", json={"query": "What does the regulation say?"}, headers=API_HEADERS)
    assert qresp2.status_code == 200

    health = client.get("/health", headers=API_HEADERS)
    assert health.status_code == 200
    body = health.json()
    assert body["status"] in {"healthy", "degraded"}
