from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from langgraph.graph import END, StateGraph

from src.llm.clients import GeminiClient, GroqClient
from src.reranking.fusion import ReciprocalRankFusion
from src.reranking.flashrank import FlashRank
from src.retrieval.bm25_search import BM25Retriever
from src.retrieval.vector_search import VectorRetriever
from src.self_rag.critic import AnswerCritic
from src.self_rag.query_rewriter import QueryRewriter
from src.utils.types import QueryResponse, RetrievalResult


class GraphBuilder:
    """Builds the LangGraph workflow definition for documentation and extension."""

    def __init__(
        self,
        bm25_retriever: BM25Retriever,
        vector_retriever: VectorRetriever,
        query_rewriter: QueryRewriter,
        fusion: ReciprocalRankFusion,
        flashrank: FlashRank,
        groq_client: GroqClient,
        gemini_client: GeminiClient,
        critic: AnswerCritic,
    ) -> None:
        self.bm25_retriever = bm25_retriever
        self.vector_retriever = vector_retriever
        self.query_rewriter = query_rewriter
        self.fusion = fusion
        self.flashrank = flashrank
        self.groq_client = groq_client
        self.gemini_client = gemini_client
        self.critic = critic

    def build(self):
        graph = StateGraph(dict)
        graph.add_node("query_router", lambda state: state)
        graph.add_node("query_rewriter", lambda state: state)
        graph.add_node("hybrid_retriever", lambda state: state)
        graph.add_node("context_compressor", lambda state: state)
        graph.add_node("generator", lambda state: state)
        graph.add_node("critic", lambda state: state)

        graph.set_entry_point("query_router")
        graph.add_edge("query_router", "query_rewriter")
        graph.add_edge("query_rewriter", "hybrid_retriever")
        graph.add_edge("hybrid_retriever", "context_compressor")
        graph.add_edge("context_compressor", "generator")
        graph.add_edge("generator", "critic")
        graph.add_conditional_edges("critic", lambda state: "end", {"end": END})
        return graph.compile()
