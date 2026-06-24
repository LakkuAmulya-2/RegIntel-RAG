# RegIntel RAG – Enterprise Regulatory Intelligence Platform

RegIntel RAG is an enterprise-grade regulatory intelligence platform designed to demonstrate high-confidence retrieval-augmented generation with production-level workflow orchestration, observability, and API-first delivery.

## Overview

Built for regulated business users and compliance teams, RegIntel RAG combines hybrid retrieval, persistent vector search, query rewriting, and a self-correcting critique loop to deliver grounded answers with source citations.

Key capabilities:
- Document ingestion for PDF, DOCX, and TXT
- Parent-child chunking with metadata preservation
- Hybrid retrieval using BM25 and Chroma vector search
- Re-ranking via Reciprocal Rank Fusion and FlashRank
- Self-RAG critique loop with Gemini evaluation
- LangGraph workflow orchestration
- Langfuse observability for query tracing and metrics
- API-first backend with FastAPI and a Streamlit interface

## Architecture

The platform is organized into modular layers:

- **Ingestion**: parses PDF, DOCX, and TXT sources; extracts text and metadata
- **Chunking**: applies parent-child chunking and produces context-rich document fragments
- **Retrieval**: performs BM25 and embedding search in ChromaDB, then fuses results
- **Reranking**: reorders candidate passages for relevance and answer quality
- **Self-RAG**: generates an answer, evaluates grounding & confidence, and retries if necessary
- **Observability**: records query stages, latency, token usage, and retry details in Langfuse
- **API / UI**: exposes upload, query, health, and metrics endpoints, plus a Streamlit dashboard

## System Flow Diagram

```text
User Query
    │
    ▼
query_router
    │
    ▼
query_rewriter
    │
    ▼
hybrid_retriever
    │
    ▼
reranker
    │
    ▼
context_compressor
    │
    ▼
generator
    │
    ▼
critic
    │
    ├─ if sufficient → END
    └─ if insufficient → hybrid_retriever (retry)
```

## Core Components

- `src/ingestion/` — document parsing and chunk creation
- `src/chunking/` — text splitting and metadata preservation
- `src/retrieval/` — BM25 search, vector search, hybrid retrieval, and context compression
- `src/reranking/` — reciprocal rank fusion and FlashRank-style sorting
- `src/graph/` — LangGraph workflow implementation
- `src/self_rag/` — critique loop and answer validation logic
- `src/monitoring/` — Langfuse telemetry integration
- `src/api/` — FastAPI endpoints and request handling
- `frontend/` — Streamlit user interface

## Getting Started

1. Copy `.env.example` to `.env`.
2. Populate provider credentials and secure secrets.
3. Install dependencies:
   ```bash
   make install
   ```
4. Start the backend:
   ```bash
   make api
   ```
5. Start the frontend:
   ```bash
   make frontend
   ```

## Docker Deployment

The project includes container support with Docker Compose.

```bash
make docker-build
make docker-up
```

Access the API at `http://localhost:8080` and the Streamlit UI at `http://localhost:8501`.

## CI/CD

GitHub Actions workflow templates live in `deploy/github-workflows/` (copy into `.github/workflows/` to enable CI on push or pull request).

## Production Considerations

- Keep `.env` excluded from source control
- Use a managed Redis instance for cache persistence
- Replace SQLite with a stronger relational database for scale
- Secure API access with authentication and HTTPS
- Monitor runtime metrics and Langfuse traces continuously

## Why this architecture

This design is built to satisfy enterprise RAG expectations by separating responsibilities, enforcing retriever and ranking layers, and enabling self-correction.

- **Modular services** let teams maintain ingestion, retrieval, ranking, and generation independently.
- **Hybrid retrieval** improves relevance and reduces hallucination risk by blending BM25 and vector search.
- **Self-RAG critique loop** ensures answer quality on each request through grounding and confidence validation.
- **Observability** with Langfuse captures the query journey, retry behavior, and token usage.
- **API-first delivery** supports easy integration with business applications, dashboards, and automation.

## Notes

This repository is intentionally structured to support a production-quality narrative: clear abstraction boundaries, reusable services, and observability for enterprise RAG deployments.

## Production Commands

- Install dependencies:
  ```bash
  make install
  ```
- Run API locally:
  ```bash
  make api
  ```
- Run Streamlit frontend:
  ```bash
  make frontend
  ```
- Run tests:
  ```bash
  make test
  ```
- Build Docker image:
  ```bash
  make docker-build
  ```
- Start containers:
  ```bash
  make docker-up
  ```
- Stop containers:
  ```bash
  make docker-down
  ```

## Deployment

1. Create a `.env` file from `.env.example`.
2. Set real API keys for Groq, Gemini, and Langfuse.
3. Start with Docker Compose:
   ```bash
   docker compose up --build
   ```
4. Access the API at `http://localhost:8080` and the frontend at `http://localhost:8501`.
