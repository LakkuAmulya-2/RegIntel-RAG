from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from src.llm.clients import GroqClient
from src.monitoring.langfuse_tracker import LangfuseTracker
from src.retrieval.pipeline import RetrievalPipeline
from src.self_rag.critic import AnswerCritic
from src.utils.types import QueryResponse, RetrievalResult


class SelfRAGOrchestrator:
    def __init__(
        self,
        pipeline: RetrievalPipeline,
        generator: GroqClient,
        critic: AnswerCritic,
        tracker: LangfuseTracker,
        max_retries: int = 2,
    ) -> None:
        self._pipeline = pipeline
        self._generator = generator
        self._critic = critic
        self._tracker = tracker
        self._max_retries = max_retries

    def answer(self, query: str) -> QueryResponse:
        start = time.time()
        self._tracker.start_query(query)
        rewritten = self._pipeline.rewrite(query)
        self._tracker.add_stage("query_rewrite", {"rewritten_query": rewritten})

        retry_count = 0
        final_answer = ""
        final_citations = ""
        results: List[RetrievalResult] = []
        evaluation: Dict[str, object] = {}
        current_query = rewritten
        token_usage = {"prompt_tokens": 0, "completion_tokens": 0}

        while retry_count <= self._max_retries:
            if retry_count > 0:
                current_query = self._pipeline.expand_query_for_retry(rewritten, retry_count)
            results = self._pipeline.retrieve(current_query, retry_count=retry_count)
            compressed_context = self._pipeline.compress(results)
            citations = self._pipeline.citations(results)
            self._tracker.add_stage(
                "retrieval",
                {
                    "retrieved_count": len(results),
                    "retry_count": retry_count,
                    "query": current_query,
                    "citations": citations,
                },
            )

            prompt = self._format_prompt(query, rewritten, compressed_context, citations)
            self._tracker.add_stage("prompt", {"prompt_length": len(prompt.split())})
            final_answer, token_usage = self._generator.generate(prompt)
            self._tracker.add_stage("generation", {"answer": final_answer, "token_usage": token_usage})

            evaluation = self._critic.evaluate(final_answer, rewritten, citations)
            self._tracker.add_stage("evaluation", evaluation)

            if self._critic.is_sufficient(evaluation):
                final_citations = citations
                break

            retry_count += 1
            if retry_count > self._max_retries:
                final_citations = citations
                break

        latency_ms = int((time.time() - start) * 1000)
        self._tracker.finalize(final_answer, retry_count, latency_ms, token_usage)

        return QueryResponse(
            answer=final_answer,
            citations=[{"source": c} for c in final_citations.split("\n") if c],
            query=rewritten,
        )

    def _format_prompt(
        self,
        user_query: str,
        rewritten_query: str,
        context: str,
        citations: str,
    ) -> str:
        return (
            "You are an enterprise regulatory intelligence assistant. Use the supplied evidence to answer the user query. "
            "Cite sources using the provided metadata label list. Do not hallucinate.\n\n"
            f"User query: {user_query}\n"
            f"Rewritten query: {rewritten_query}\n\n"
            "Context:\n"
            f"{context}\n\n"
            "Sources:\n"
            f"{citations}\n\n"
            "Answer with citations in brackets and a short summary."
        )
