from __future__ import annotations

from typing import List

from src.reranking.flashrank import FlashRank
from src.retrieval.context_compressor import ContextCompressor
from src.retrieval.repository import RetrievalRepository
from src.self_rag.query_rewriter import QueryRewriter
from src.settings import settings
from src.utils.types import RetrievalResult


class RetrievalPipeline:
    def __init__(
        self,
        repository: RetrievalRepository,
        query_rewriter: QueryRewriter,
        flash_rank: FlashRank,
        compressor: ContextCompressor,
    ) -> None:
        self._repository = repository
        self._query_rewriter = query_rewriter
        self._flash_rank = flash_rank
        self._compressor = compressor

    def rewrite(self, query: str) -> str:
        return self._query_rewriter.rewrite(query)

    def expand_query_for_retry(self, query: str, retry_count: int) -> str:
        return self._query_rewriter.expand_for_retry(query, retry_count)

    def retrieve(self, query: str, top_k: int | None = None, retry_count: int = 0) -> List[RetrievalResult]:
        base_k = top_k or settings.retrieval_top_k
        effective_k = base_k + (retry_count * 4)
        results = self._repository.retrieve(query, top_k=effective_k)
        return self._flash_rank.rerank(results, query=query, top_k=settings.rerank_top_k + retry_count * 2)

    def compress(self, results: List[RetrievalResult]) -> str:
        return self._compressor.compress(results)

    def citations(self, results: List[RetrievalResult]) -> str:
        citations = []
        for result in results:
            metadata = result.metadata
            citations.append(
                f"[{metadata.get('document_name')}:{metadata.get('page_number') or metadata.get('chunk_index')} | {metadata.get('section')} ]"
            )
        return "\n".join(dict.fromkeys(citations))
