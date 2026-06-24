from __future__ import annotations

from pathlib import Path
from typing import Iterable, List

from src.chunking.splitter import ChunkSplitter
from src.ingestion.parser import DocumentParser
from src.utils.types import ChunkRecord


class IngestionService:
    def __init__(self, parser: DocumentParser, splitter: ChunkSplitter) -> None:
        self._parser = parser
        self._splitter = splitter

    def ingest(self, path: Path) -> List[ChunkRecord]:
        raw_records = self._parser.parse(path)
        return self._splitter.split(raw_records)

    def ingest_many(self, paths: Iterable[Path]) -> List[ChunkRecord]:
        chunks: list[ChunkRecord] = []
        for path in paths:
            chunks.extend(self.ingest(path))
        return chunks
