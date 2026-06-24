from __future__ import annotations

from typing import List

from pydantic import BaseModel


class UploadResponse(BaseModel):
    filename: str
    ingested_chunks: int


class QueryRequest(BaseModel):
    query: str


class QueryResponseBody(BaseModel):
    query: str
    answer: str
    citations: List[str]


class AsyncQueryResponse(BaseModel):
    job_id: str
    status: str


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    result: QueryResponseBody | None = None
    error: str | None = None


class HealthResponse(BaseModel):
    status: str
    database: str
    redis: str
    chroma_store: str
