from __future__ import annotations

import logging
import time
from typing import Any, Dict, Optional

from src.settings import settings

logger = logging.getLogger(__name__)


class LangfuseTracker:
    def __init__(self) -> None:
        self._client = None
        self._trace = None
        self._event_data: dict[str, Any] = {}
        if settings.langfuse_public_key and settings.langfuse_secret_key:
            try:
                from langfuse import Langfuse

                self._client = Langfuse(
                    public_key=settings.langfuse_public_key,
                    secret_key=settings.langfuse_secret_key,
                    host=settings.langfuse_host,
                )
            except Exception as exc:  # pragma: no cover
                logger.warning("Langfuse unavailable: %s", exc)

    def start_query(self, query: str) -> None:
        self._event_data = {
            "user_query": query,
            "start_time": time.time(),
            "stages": [],
        }
        if self._client is not None:
            self._trace = self._client.trace(name="regintel_query", input={"query": query})

    def add_stage(self, name: str, payload: Dict[str, Any]) -> None:
        self._event_data["stages"].append({"name": name, **payload})
        if self._trace is not None:
            self._trace.span(name=name, metadata=payload)

    def finalize(self, answer: str, retry_count: int, latency_ms: float, token_usage: Dict[str, int]) -> None:
        self._event_data.update(
            {
                "final_answer": answer,
                "retry_count": retry_count,
                "latency_ms": latency_ms,
                "token_usage": token_usage,
                "end_time": time.time(),
            }
        )
        if self._trace is not None:
            self._trace.update(output={"answer": answer, "retry_count": retry_count})
            if self._client is not None:
                self._client.flush()
