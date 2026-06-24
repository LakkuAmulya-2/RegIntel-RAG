import json

from src.self_rag.query_rewriter import QueryRewriter


class _MockGroq:
    def generate(self, prompt: str):
        return "rewritten query text", {"prompt_tokens": 1, "completion_tokens": 1}


def test_query_rewriter_unpacks_tuple() -> None:
    rewriter = QueryRewriter(_MockGroq())
    assert rewriter.rewrite("compliance policy") == "rewritten query text"
    assert rewriter.expand_for_retry("compliance policy", 1) == "rewritten query text"
