from __future__ import annotations

from src.llm.clients import GroqClient


class QueryRewriter:
    def __init__(self, client: GroqClient) -> None:
        self._client = client

    def rewrite(self, query: str) -> str:
        prompt = (
            "Rewrite the user query into a concise regulatory intelligence retrieval query. "
            "Preserve intent and emphasize relevant compliance terms.\n\n"
            f"User query: {query}\n\nRewritten query:"
        )
        rewritten, _ = self._client.generate(prompt)
        return rewritten.strip()

    def expand_for_retry(self, query: str, retry_count: int) -> str:
        prompt = (
            "Broaden this regulatory retrieval query to improve recall on retry. "
            "Add synonyms, related compliance terms, and alternate phrasing. "
            f"Retry attempt: {retry_count}.\n\n"
            f"Query: {query}\n\nExpanded query:"
        )
        expanded, _ = self._client.generate(prompt)
        return expanded.strip()
