from __future__ import annotations

from typing import List

from src.utils.types import RetrievalResult


class ContextCompressor:
    def compress(self, documents: List[RetrievalResult], max_words: int = 400) -> str:
        if not documents:
            return ""
        sorted_docs = sorted(documents, key=lambda doc: doc.score, reverse=True)
        sections: list[str] = []
        remaining = max_words
        for document in sorted_docs:
            text = document.context_text
            text_words = text.split()
            if len(text_words) <= remaining:
                sections.append(text)
                remaining -= len(text_words)
            else:
                sections.append(" ".join(text_words[:remaining]))
                break
        return "\n\n---\n\n".join(sections)
