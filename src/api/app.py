from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import shutil
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from src.api.middleware import AuditMiddleware, RequestIdMiddleware
from src.api.schemas import (
    AsyncQueryResponse,
    HealthResponse,
    JobStatusResponse,
    QueryRequest,
    QueryResponseBody,
    UploadResponse,
)
from src.api.security import get_api_key, rate_limit_dependency
from src.chunking.splitter import ChunkSplitter
from src.graph.graph_flow import GraphFlow
from src.ingestion.parser import DocumentParser
from src.ingestion.repository import DocumentRepository
from src.ingestion.service import IngestionService
from src.llm.clients import GeminiClient, GroqClient
from src.monitoring.langfuse_tracker import LangfuseTracker
from src.reranking.flashrank import FlashRank
from src.retrieval.context_compressor import ContextCompressor
from src.retrieval.pipeline import RetrievalPipeline
from src.retrieval.repository import RetrievalRepository
from src.self_rag.critic import AnswerCritic
from src.self_rag.query_rewriter import QueryRewriter
from src.settings import settings, validate_production_settings
from src.utils.cache import RedisCache
from src.utils.database import init_db
from src.utils.fs_utils import secure_filename
from src.utils.health import check_health
from src.utils.logging import configure_logging
from src.utils.s3_storage import upload_to_s3
from src.utils.virus_scan import scan_file
from src.workers.tasks import get_job_status, submit_query_job

try:
    from prometheus_fastapi_instrumentator import Instrumentator
except Exception:  # pragma: no cover
    Instrumentator = None

logger = logging.getLogger(__name__)

app = FastAPI(title="RegIntel RAG", version="2.0.0")
app.add_middleware(AuditMiddleware)
app.add_middleware(RequestIdMiddleware)
if Instrumentator is not None:
    Instrumentator().instrument(app).expose(app)
app.state.upload_dir = Path("./data/uploads")
app.state.document_repository: DocumentRepository | None = None
app.state.retrieval_repository: RetrievalRepository | None = None
app.state.graph_flow: GraphFlow | None = None
app.state.cache: RedisCache | None = None


def _build_graph_flow(retrieval_repository: RetrievalRepository) -> GraphFlow:
    query_rewriter = QueryRewriter(GroqClient())
    pipeline = RetrievalPipeline(
        repository=retrieval_repository,
        query_rewriter=query_rewriter,
        flash_rank=FlashRank(),
        compressor=ContextCompressor(),
    )
    return GraphFlow(
        pipeline=pipeline,
        generator=GroqClient(),
        critic=AnswerCritic(GeminiClient(), confidence_threshold=settings.self_rag_confidence_threshold),
        tracker=LangfuseTracker(),
        max_retries=settings.self_rag_max_retries,
    )


@app.on_event("startup")
async def startup_event() -> None:
    configure_logging()
    validate_production_settings()
    init_db()
    settings.chroma_db_dir.mkdir(parents=True, exist_ok=True)
    app.state.upload_dir.mkdir(parents=True, exist_ok=True)
    app.state.cache = RedisCache()
    document_repository = DocumentRepository()
    retrieval_repository = RetrievalRepository(documents=document_repository.list_chunks())
    app.state.document_repository = document_repository
    app.state.retrieval_repository = retrieval_repository
    app.state.graph_flow = _build_graph_flow(retrieval_repository)


def _process_upload(path: Path, original_filename: str) -> UploadResponse:
    clean, reason = scan_file(path)
    if not clean:
        try:
            path.unlink()
        except OSError:
            pass
        raise HTTPException(status_code=400, detail=f"Uploaded file failed virus scan: {reason}")

    upload_to_s3(path, key=path.name)

    parser = DocumentParser()
    splitter = ChunkSplitter()
    ingestion_service = IngestionService(parser=parser, splitter=splitter)
    chunks = ingestion_service.ingest(path)

    document_repository = app.state.document_repository
    retrieval_repository = app.state.retrieval_repository
    cache = app.state.cache
    if document_repository is None or retrieval_repository is None or cache is None:
        raise HTTPException(status_code=500, detail="Application not initialized")

    if document_repository.document_exists(original_filename):
        raise HTTPException(status_code=409, detail="Document with this filename already exists")

    document_id = document_repository.save_document(original_filename, str(path), chunks)
    chunks_with_ids = document_repository.get_chunks_for_document(document_id)
    retrieval_repository.add_documents(chunks_with_ids)
    cache.bump_corpus_version()

    return UploadResponse(filename=original_filename, ingested_chunks=len(chunks))


def _process_query(query: str) -> QueryResponseBody:
    cache = app.state.cache
    graph_flow = app.state.graph_flow
    if cache is None or graph_flow is None:
        raise HTTPException(status_code=500, detail="Application not initialized")

    cache_key = cache.build_query_cache_key(query)
    cached = cache.get(cache_key)
    if cached:
        cached_payload = json.loads(cached)
        return QueryResponseBody(
            query=query,
            answer=cached_payload["answer"],
            citations=cached_payload["citations"],
        )

    response = graph_flow.execute(query)
    payload = {
        "answer": response.answer,
        "citations": [citation["source"] for citation in response.citations],
    }
    cache.set(cache_key, json.dumps(payload), ex=settings.query_cache_ttl_seconds)
    return QueryResponseBody(query=response.query, answer=response.answer, citations=payload["citations"])


@app.post("/documents/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    api_key: str = Depends(get_api_key),
    _rl=Depends(rate_limit_dependency()),
) -> UploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="File name is required")

    filename = secure_filename(file.filename)
    allowed_ext = {".pdf", ".docx", ".txt"}
    if not any(filename.lower().endswith(ext) for ext in allowed_ext):
        raise HTTPException(status_code=400, detail="Unsupported file extension")

    contents = await file.read()
    if len(contents) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="File exceeds maximum upload size")

    upload_dir: Path = app.state.upload_dir
    path = upload_dir / filename
    path.write_bytes(contents)

    return await asyncio.to_thread(_process_upload, path, file.filename)


@app.post("/query", response_model=QueryResponseBody)
async def query_endpoint(
    request: QueryRequest,
    api_key: str = Depends(get_api_key),
    _rl=Depends(rate_limit_dependency()),
) -> QueryResponseBody:
    return await asyncio.to_thread(_process_query, request.query)


@app.post("/query/async", response_model=AsyncQueryResponse)
async def query_async_endpoint(
    request: QueryRequest,
    api_key: str = Depends(get_api_key),
    _rl=Depends(rate_limit_dependency()),
) -> AsyncQueryResponse:
    job_id = await submit_query_job(request.query)
    return AsyncQueryResponse(job_id=job_id, status="queued")


@app.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def job_status(job_id: str, api_key: str = Depends(get_api_key)) -> JobStatusResponse:
    status = await get_job_status(job_id)
    if status is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobStatusResponse(**status)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    result = check_health(app.state.retrieval_repository, app.state.cache)
    return HealthResponse(**result)


@app.get("/metrics")
async def metrics() -> Any:
    retrieval_repository = app.state.retrieval_repository
    document_repository = app.state.document_repository
    cache = app.state.cache
    return {
        "document_count": retrieval_repository.document_count if retrieval_repository else 0,
        "vector_count": retrieval_repository.vector_count() if retrieval_repository else 0,
        "stored_documents": document_repository.count_documents() if document_repository else 0,
        "corpus_version": cache.get_corpus_version() if cache else 0,
        "environment": settings.app_env,
    }
