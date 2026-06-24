from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from langgraph.graph import END, StateGraph

from src.llm.clients import GroqClient
from src.monitoring.langfuse_tracker import LangfuseTracker
from src.retrieval.pipeline import RetrievalPipeline
from src.self_rag.critic import AnswerCritic
from src.utils.types import QueryResponse, RetrievalResult


class GraphFlow:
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
        self._graph = self._build_graph()

    def _build_graph(self):
        graph = StateGraph(dict)
        graph.add_node("query_router", self._query_router)
        graph.add_node("query_rewriter", self._query_rewriter)
        graph.add_node("hybrid_retriever", self._hybrid_retriever)
        graph.add_node("context_compressor", self._context_compressor)
        graph.add_node("generator", self._generator_node)
        graph.add_node("critic", self._critic_node)

        graph.set_entry_point("query_router")
        graph.add_edge("query_router", "query_rewriter")
        graph.add_edge("query_rewriter", "hybrid_retriever")
        graph.add_edge("hybrid_retriever", "context_compressor")
        graph.add_edge("context_compressor", "generator")
        graph.add_edge("generator", "critic")
        graph.add_conditional_edges(
            "critic",
            self._route_after_critic,
            {"retry": "hybrid_retriever", "end": END},
        )
        return graph.compile()

    def execute(self, query: str) -> QueryResponse:
        state: dict[str, Any] = {
            "user_query": query,
            "current_query": query,
            "retry_count": 0,
            "results": [],
            "citations": "",
            "answer": "",
            "rewritten_query": "",
            "evaluation": {},
            "token_usage": {"prompt_tokens": 0, "completion_tokens": 0},
            "start_time": time.time(),
            "latency_ms": 0,
        }
        self._tracker.start_query(query)
        final_state = self._graph.invoke(state)
        final_state["latency_ms"] = int((time.time() - final_state["start_time"]) * 1000)
        self._tracker.finalize(
            answer=final_state["answer"],
            retry_count=final_state["retry_count"],
            latency_ms=final_state["latency_ms"],
            token_usage=final_state["token_usage"],
        )
        citations = [
            {"source": line}
            for line in final_state["citations"].split("\n")
            if line.strip()
        ]
        return QueryResponse(
            answer=final_state["answer"],
            citations=citations,
            query=final_state["rewritten_query"],
        )

    def _route_after_critic(self, state: Dict[str, Any]) -> str:
        if state.get("should_retry") and state["retry_count"] <= self._max_retries:
            return "retry"
        return "end"

    def _query_router(self, state: Dict[str, Any]) -> Dict[str, Any]:
        self._tracker.add_stage("query_router", {"route": "regulatory_intelligence"})
        return state

    def _query_rewriter(self, state: Dict[str, Any]) -> Dict[str, Any]:
        rewritten = self._pipeline.rewrite(state["user_query"])
        state["rewritten_query"] = rewritten
        state["current_query"] = rewritten
        self._tracker.add_stage("query_rewriter", {"rewritten_query": rewritten})
        return state

    def _hybrid_retriever(self, state: Dict[str, Any]) -> Dict[str, Any]:
        retry_count = state.get("retry_count", 0)
        if retry_count > 0:
            state["current_query"] = self._pipeline.expand_query_for_retry(
                state["rewritten_query"], retry_count
            )
        results = self._pipeline.retrieve(state["current_query"], retry_count=retry_count)
        state["results"] = results
        self._tracker.add_stage(
            "hybrid_retriever",
            {
                "retrieved_count": len(results),
                "retry_count": retry_count,
                "query": state["current_query"],
                "top_scores": [result.score for result in results[:5]],
            },
        )
        return state

    def _context_compressor(self, state: Dict[str, Any]) -> Dict[str, Any]:
        results: List[RetrievalResult] = state["results"]
        context = self._pipeline.compress(results)
        citations = self._pipeline.citations(results)
        state["compressed_context"] = context
        state["citations"] = citations
        self._tracker.add_stage(
            "context_compressor",
            {"context_length": len(context.split()), "citations": citations},
        )
        return state

    def _generator_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        prompt = self._format_prompt(
            user_query=state["user_query"],
            rewritten_query=state["rewritten_query"],
            context=state["compressed_context"],
            citations=state["citations"],
        )
        self._tracker.add_stage("generator", {"prompt_length": len(prompt.split())})
        answer, token_usage = self._generator.generate(prompt)
        state["answer"] = answer
        state["token_usage"] = token_usage
        return state

    def _critic_node(self, state: Dict[str, Any]) -> Dict[str, Any]:
        evaluation = self._critic.evaluate(state["answer"], state["rewritten_query"], state["citations"])
        should_retry = self._critic.should_retry(evaluation, state["retry_count"], self._max_retries)
        state["evaluation"] = evaluation
        state["should_retry"] = should_retry
        if should_retry:
            state["retry_count"] = state.get("retry_count", 0) + 1
        self._tracker.add_stage(
            "critic",
            {
                "evaluation": evaluation,
                "should_retry": should_retry,
                "retry_count": state["retry_count"],
            },
        )
        return state

    def _format_prompt(
        self,
        user_query: str,
        rewritten_query: str,
        context: str,
        citations: str,
    ) -> str:
        return (
            "You are an enterprise regulatory intelligence assistant. Use only the supplied evidence to answer the user query. "
            "Provide sources in brackets and do not hallucinate.\n\n"
            f"User query: {user_query}\n"
            f"Rewritten query: {rewritten_query}\n\n"
            "Context:\n"
            f"{context}\n\n"
            "Sources:\n"
            f"{citations}\n\n"
            "Answer with citations in brackets. Keep the response concise and grounded."
        )
