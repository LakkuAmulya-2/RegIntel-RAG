from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import List

import docx
import pdfplumber

from src.utils.types import ChunkRecord


class DocumentParser:
    def parse(self, path: Path) -> List[ChunkRecord]:
        extension = path.suffix.lower()
        if extension == ".pdf":
            return self._parse_pdf(path)
        if extension == ".docx":
            return self._parse_docx(path)
        if extension == ".txt":
            return self._parse_txt(path)
        raise ValueError(f"Unsupported document type: {extension}")

    def _common_metadata(self, path: Path, section: str, page_number: int | None = None) -> dict:
        return {
            "source": str(path),
            "document_name": path.name,
            "section": section,
            "page_number": page_number,
            "ingestion_date": datetime.utcnow().isoformat(),
        }

    def _parse_pdf(self, path: Path) -> List[ChunkRecord]:
        records: list[ChunkRecord] = []
        with pdfplumber.open(path) as pdf:
            for index, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                if text.strip():
                    records.append(
                        ChunkRecord(text=text, metadata=self._common_metadata(path, "page", index))
                    )
        return records

    def _parse_docx(self, path: Path) -> List[ChunkRecord]:
        document = docx.Document(path)
        paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
        if not paragraphs:
            return []
        return [
            ChunkRecord(
                text="\n\n".join(paragraphs),
                metadata=self._common_metadata(path, "document"),
            )
        ]

    def _parse_txt(self, path: Path) -> List[ChunkRecord]:
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            return []
        return [ChunkRecord(text=text, metadata=self._common_metadata(path, "document"))]
