from __future__ import annotations

import logging
from typing import List

from flashrank import Ranker, RerankRequest

from src.settings import settings
from src.utils.types import RetrievalResult

logger = logging.getLogger(__name__)


class FlashRank:
    def __init__(self) -> None:
        try:
            self._ranker = Ranker(model_name=settings.flashrank_model_name, cache_dir="./.flashrank_cache")
            self._enabled = True
        except Exception as exc:  # pragma: no cover - model download may fail in CI
            logger.warning("FlashRank unavailable, falling back to score sort: %s", exc)
            self._ranker = None
            self._enabled = False

    def rerank(self, documents: List[RetrievalResult], query: str, top_k: int = 8) -> List[RetrievalResult]:
        if not documents:
            return []
        if not self._enabled or self._ranker is None:
            return sorted(documents, key=lambda item: item.score, reverse=True)[:top_k]

        passages = [
            {"id": str(index), "text": doc.context_text}
            for index, doc in enumerate(documents)
        ]
        request = RerankRequest(query=query, passages=passages)
        ranked = self._ranker.rerank(request)
        id_to_doc = {str(index): documents[index] for index in range(len(documents))}
        output: list[RetrievalResult] = []
        for item in ranked[:top_k]:
            doc = id_to_doc.get(str(item["id"]))
            if doc is None:
                continue
            output.append(
                RetrievalResult(
                    content=doc.content,
                    score=float(item.get("score", doc.score)),
                    metadata=dict(doc.metadata),
                )
            )
        return output
