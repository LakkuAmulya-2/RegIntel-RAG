from __future__ import annotations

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
from src.self_rag.orchestrator import SelfRAGOrchestrator
from src.self_rag.query_rewriter import QueryRewriter
from src.settings import settings
from src.utils.database import init_db


def get_ingestion_service() -> IngestionService:
    return IngestionService(parser=DocumentParser(), splitter=ChunkSplitter())


def get_document_repository() -> DocumentRepository:
    init_db()
    return DocumentRepository()


def get_retrieval_repository() -> RetrievalRepository:
    return RetrievalRepository(documents=get_document_repository().list_chunks())


def get_retrieval_pipeline() -> RetrievalPipeline:
    return RetrievalPipeline(
        repository=get_retrieval_repository(),
        query_rewriter=QueryRewriter(GroqClient()),
        flash_rank=FlashRank(),
        compressor=ContextCompressor(),
    )


def get_self_rag_orchestrator() -> SelfRAGOrchestrator:
    return SelfRAGOrchestrator(
        pipeline=get_retrieval_pipeline(),
        generator=GroqClient(),
        critic=AnswerCritic(GeminiClient(), confidence_threshold=settings.self_rag_confidence_threshold),
        tracker=LangfuseTracker(),
        max_retries=settings.self_rag_max_retries,
    )


def get_graph_flow() -> GraphFlow:
    repository = get_retrieval_repository()
    return GraphFlow(
        pipeline=RetrievalPipeline(
            repository=repository,
            query_rewriter=QueryRewriter(GroqClient()),
            flash_rank=FlashRank(),
            compressor=ContextCompressor(),
        ),
        generator=GroqClient(),
        critic=AnswerCritic(GeminiClient(), confidence_threshold=settings.self_rag_confidence_threshold),
        tracker=LangfuseTracker(),
        max_retries=settings.self_rag_max_retries,
    )
