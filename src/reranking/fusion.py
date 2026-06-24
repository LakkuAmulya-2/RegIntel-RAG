from __future__ import annotations

from typing import List

from src.utils.types import RetrievalResult


class ReciprocalRankFusion:
    def fuse(self, lists: List[List[RetrievalResult]], top_k: int = 10, k: int = 60) -> List[RetrievalResult]:
        rank_scores: dict[str, float] = {}
        merged: dict[str, RetrievalResult] = {}

        for result_list in lists:
            for rank, item in enumerate(result_list, start=1):
                key = item.metadata.get("chunk_id") or item.content
                score = 1.0 / (k + rank)
                rank_scores[key] = rank_scores.get(key, 0.0) + score
                if key not in merged:
                    merged[key] = RetrievalResult(
                        content=item.content,
                        score=rank_scores[key],
                        metadata=dict(item.metadata),
                    )

        sorted_items = sorted(merged.values(), key=lambda item: rank_scores[item.metadata.get("chunk_id") or item.content], reverse=True)
        for item in sorted_items:
            key = item.metadata.get("chunk_id") or item.content
            item.score = rank_scores[key]
        return sorted_items[:top_k]
