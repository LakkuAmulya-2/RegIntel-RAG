from __future__ import annotations

import logging
from typing import Any, Dict, Tuple

from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from tenacity import retry, stop_after_attempt, wait_exponential

from src.settings import settings

logger = logging.getLogger(__name__)


class GroqClient:
    def __init__(self) -> None:
        self._client = ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model_name,
            temperature=0.0,
            max_tokens=1024,
            timeout=settings.llm_timeout_seconds,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        reraise=True,
    )
    def generate(self, prompt: str) -> Tuple[str, Dict[str, int]]:
        response = self._client.invoke([HumanMessage(content=prompt)])
        content = str(response.content)
        usage = getattr(response, "usage_metadata", None) or {}
        prompt_tokens = int(usage.get("input_tokens", 0) or 0)
        completion_tokens = int(usage.get("output_tokens", 0) or 0)
        if not prompt_tokens and not completion_tokens:
            prompt_tokens = max(1, len(prompt.split()))
            completion_tokens = max(1, len(content.split()))
        return content, {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
        }


class GeminiClient:
    def __init__(self) -> None:
        self._client = ChatGoogleGenerativeAI(
            google_api_key=settings.gemini_api_key,
            model=settings.gemini_model_name,
            temperature=0.0,
            max_output_tokens=512,
            timeout=settings.llm_timeout_seconds,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        reraise=True,
    )
    def evaluate(self, prompt: str) -> Dict[str, Any]:
        response = self._client.invoke([HumanMessage(content=prompt)])
        return {"evaluation": str(response.content)}
