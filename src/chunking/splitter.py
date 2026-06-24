from __future__ import annotations

import re
import uuid
from typing import Iterable, List

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.settings import settings
from src.utils.types import ChunkRecord


class ChunkSplitter:
    """Parent-child chunking: large parent sections with smaller searchable children."""

    def __init__(
        self,
        parent_chunk_size: int | None = None,
        child_chunk_size: int | None = None,
        child_chunk_overlap: int | None = None,
    ) -> None:
        self._parent_size = parent_chunk_size or settings.parent_chunk_size
        self._child_size = child_chunk_size or settings.child_chunk_size
        self._child_overlap = child_chunk_overlap or settings.child_chunk_overlap
        self._parent_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self._parent_size,
            chunk_overlap=0,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        self._child_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self._child_size,
            chunk_overlap=self._child_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def split(self, records: Iterable[ChunkRecord]) -> List[ChunkRecord]:
        chunks: list[ChunkRecord] = []
        for record in records:
            parent_sections = self._parent_splitter.split_text(record.text)
            for parent_index, parent_text in enumerate(parent_sections, start=1):
                parent_id = str(uuid.uuid4())
                parent_metadata = dict(record.metadata)
                parent_metadata.update(
                    {
                        "chunk_role": "parent",
                        "parent_id": parent_id,
                        "parent_index": parent_index,
                        "section": record.metadata.get("section"),
                    }
                )
                chunks.append(ChunkRecord(text=parent_text, metadata=parent_metadata))

                child_pieces = self._child_splitter.split_text(parent_text)
                for child_index, child_text in enumerate(child_pieces, start=1):
                    child_metadata = dict(record.metadata)
                    child_metadata.update(
                        {
                            "chunk_role": "child",
                            "parent_id": parent_id,
                            "parent_index": parent_index,
                            "parent_text": parent_text,
                            "chunk_index": child_index,
                            "section": record.metadata.get("section"),
                        }
                    )
                    chunks.append(ChunkRecord(text=child_text, metadata=child_metadata))
        return chunks
