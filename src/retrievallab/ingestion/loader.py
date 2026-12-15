from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List
from pypdf import PdfReader


@dataclass
class Document:
    doc_id: str
    filename: str
    text: str
    pages: List[str] = field(default_factory=list)


class DocumentLoader:
    """Loads PDF, TXT, and Markdown files into Document objects with page boundaries."""

    SUPPORTED_SUFFIXES = {".pdf", ".txt", ".md", ".markdown"}

    def load(self, path: str | Path) -> Document:
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Document not found: {p}")
        suffix = p.suffix.lower()
        if suffix not in self.SUPPORTED_SUFFIXES:
            raise ValueError(f"Unsupported file type: {suffix}")

        if suffix == ".pdf":
            return self._load_pdf(p)
        return self._load_text(p)

    def _load_text(self, path: Path) -> Document:
        text = path.read_text(encoding="utf-8", errors="ignore")
        pages = text.split("\f") if "\f" in text else [text]
        return Document(
            doc_id=path.name,
            filename=path.name,
            text=text,
            pages=[p.strip() for p in pages if p.strip()] or [text],
        )

    def _load_pdf(self, path: Path) -> Document:
        reader = PdfReader(str(path))
        pages: List[str] = []
        for page in reader.pages:
            pages.append(page.extract_text() or "")
        full_text = "\n\n".join(pages)
        return Document(
            doc_id=path.name,
            filename=path.name,
            text=full_text,
            pages=pages or [full_text],
        )