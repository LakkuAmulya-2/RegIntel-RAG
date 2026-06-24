from src.retrieval.bm25_search import BM25Retriever
from src.reranking.fusion import ReciprocalRankFusion
from src.utils.types import ChunkRecord, RetrievalResult


def test_bm25_retrieval_scores() -> None:
    documents = [
        ChunkRecord(
            text="Regulation compliance policy",
            metadata={"document_name": "doc1", "chunk_role": "child", "chunk_id": "1"},
        ),
        ChunkRecord(
            text="Enterprise risk management and controls",
            metadata={"document_name": "doc2", "chunk_role": "child", "chunk_id": "2"},
        ),
    ]
    retriever = BM25Retriever(documents)
    results = retriever.retrieve("compliance policy", top_k=2)

    assert len(results) >= 1
    assert results[0].metadata["document_name"] == "doc1"


def test_rrf_propagates_scores() -> None:
    list_a = [
        RetrievalResult("alpha", 1.0, {"chunk_id": "a"}),
        RetrievalResult("beta", 0.5, {"chunk_id": "b"}),
    ]
    list_b = [
        RetrievalResult("beta", 0.9, {"chunk_id": "b"}),
        RetrievalResult("gamma", 0.8, {"chunk_id": "c"}),
    ]
    fused = ReciprocalRankFusion().fuse([list_a, list_b], top_k=3)
    assert fused
    assert fused[0].score >= fused[-1].score
