from __future__ import annotations

import os
from typing import Dict, List, Optional

from src.evaluation.scorecard import EvaluationScorecard


def run_ragas_evaluation(
    questions: List[str],
    answers: List[str],
    contexts: List[List[str]],
    ground_truths: Optional[List[str]] = None,
) -> Dict[str, float]:
    """Run Ragas metrics when dependencies and API keys are available."""
    try:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import answer_relevancy, context_precision, faithfulness

        data = {
            "question": questions,
            "answer": answers,
            "contexts": contexts,
        }
        if ground_truths:
            data["ground_truth"] = ground_truths
        dataset = Dataset.from_dict(data)
        result = evaluate(dataset, metrics=[faithfulness, answer_relevancy, context_precision])
        return {k: float(v) for k, v in result.items()}
    except Exception:
        scorecard = EvaluationScorecard()
        fallback: Dict[str, float] = {}
        for question, answer, ctx in zip(questions, answers, contexts):
            scores = scorecard.score(answer, "\n".join(ctx), reference=question)
            for key, value in scores.items():
                fallback[key] = max(fallback.get(key, 0.0), value)
        return fallback
