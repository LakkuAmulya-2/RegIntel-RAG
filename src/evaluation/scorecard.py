from __future__ import annotations

from typing import Dict, Optional


class EvaluationScorecard:
    def score(self, answer: str, citations: str, reference: Optional[str] = None) -> Dict[str, float]:
        relevance = 1.0 if answer and citations else 0.0
        citation_coverage = 1.0 if citations else 0.0
        completeness = 1.0 if reference and reference in answer else 0.0
        return {
            "relevance": relevance,
            "citation_coverage": citation_coverage,
            "completeness": completeness,
        }
