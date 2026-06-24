from pathlib import Path

from src.chunking.splitter import ChunkSplitter
from src.ingestion.parser import DocumentParser


def test_text_ingestion_parent_child(tmp_path: Path) -> None:
    file_path = tmp_path / "sample.txt"
    file_path.write_text("Regulatory policy line one.\nRegulatory policy line two.", encoding="utf-8")

    parser = DocumentParser()
    splitter = ChunkSplitter(parent_chunk_size=200, child_chunk_size=40, child_chunk_overlap=5)
    chunks = splitter.split(parser.parse(file_path))

    assert len(chunks) >= 2
    roles = {chunk.metadata.get("chunk_role") for chunk in chunks}
    assert "parent" in roles
    assert "child" in roles
    child = next(c for c in chunks if c.metadata.get("chunk_role") == "child")
    assert child.metadata.get("parent_text")
