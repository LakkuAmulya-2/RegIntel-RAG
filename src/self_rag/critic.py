from __future__ import annotations

import json
import re
from typing import Any, Dict

from src.llm.clients import GeminiClient
from jsonschema import validate, ValidationError


class AnswerCritic:
    def __init__(self, client: GeminiClient, confidence_threshold: float = 0.65) -> None:
        self._client = client
        self._confidence_threshold = confidence_threshold

    def evaluate(
        self,
        answer: str,
        query: str,
        sources: str,
    ) -> Dict[str, Any]:
        prompt = (
            "Assess the answer for grounding, citation support, and confidence for a regulatory intelligence query. "
            "Answer only in JSON with keys grounded, citations, confidence, and note.\n\n"
            f"Query: {query}\n\n"
            f"Answer: {answer}\n\n"
            f"Sources: {sources}\n\n"
            "JSON:"
        )
        response = self._client.evaluate(prompt)
        evaluation_text = response.get("evaluation", "{}").strip()
        return self._parse_evaluation(evaluation_text)

    def _parse_evaluation(self, evaluation_text: str) -> Dict[str, Any]:
        try:
            sanitized = re.sub(r"[^\x00-\x7F]+", "", evaluation_text)
            if sanitized.startswith("{"):
                parsed = json.loads(sanitized)
                return self._validate_schema(parsed)
            found = re.search(r"\{.*\}", sanitized, flags=re.S)
            if found:
                parsed = json.loads(found.group(0))
                return self._validate_schema(parsed)
        except ValueError:
            pass
        return {
            "grounded": False,
            "citations": False,
            "confidence": 0.0,
            "note": "Unable to parse critic response.",
        }

    def _validate_schema(self, data: Dict[str, Any]) -> Dict[str, Any]:
        schema = {
            "type": "object",
            "properties": {
                "grounded": {"type": "boolean"},
                "citations": {"type": "boolean"},
                "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                "note": {"type": "string"},
            },
            "required": ["grounded", "citations", "confidence"],
        }
        try:
            validate(instance=data, schema=schema)
            # normalize types
            return {
                "grounded": bool(data.get("grounded", False)),
                "citations": bool(data.get("citations", False)),
                "confidence": float(data.get("confidence", 0.0)),
                "note": str(data.get("note", "")),
            }
        except ValidationError:
            return {
                "grounded": False,
                "citations": False,
                "confidence": 0.0,
                "note": "Critic response failed schema validation.",
            }

    def should_retry(self, evaluation: Dict[str, Any], retry_count: int, max_retries: int) -> bool:
        return (
            retry_count < max_retries
            and (
                not bool(evaluation.get("grounded"))
                or not bool(evaluation.get("citations"))
                or float(evaluation.get("confidence", 0.0)) < self._confidence_threshold
            )
        )

    def is_sufficient(self, evaluation: Dict[str, Any]) -> bool:
        return (
            bool(evaluation.get("grounded"))
            and bool(evaluation.get("citations"))
            and float(evaluation.get("confidence", 0.0)) >= self._confidence_threshold
        )
