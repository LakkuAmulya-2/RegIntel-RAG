from src.evaluation.ragas_runner import run_ragas_evaluation
from src.evaluation.scorecard import EvaluationScorecard


def test_scorecard_basic() -> None:
    scores = EvaluationScorecard().score("answer with cite", "[doc:1]", reference="answer")
    assert scores["relevance"] == 1.0


def test_ragas_fallback() -> None:
    scores = run_ragas_evaluation(
        questions=["What is compliance?"],
        answers=["Compliance is following rules."],
        contexts=[["Regulatory compliance policy text."]],
    )
    assert scores
