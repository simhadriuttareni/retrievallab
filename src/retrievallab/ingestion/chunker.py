from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import List

from retrievallab.ingestion.cleaner import clean_text
from retrievallab.ingestion.loader import Document


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    page: int
    text: str
    token_count: int = 0


class Chunker:
    """Base chunker interface."""

    def split(self, document: Document) -> List[Chunk]:
        raise NotImplementedError


class FixedChunker(Chunker):
    """Sliding-window character chunker preserving page numbers."""

    def __init__(self, chunk_size: int = 450, chunk_overlap: int = 60) -> None:
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split(self, document: Document) -> List[Chunk]:
        chunks: List[Chunk] = []
        step = self.chunk_size - self.chunk_overlap
        idx = 0
        for page_num, raw_page in enumerate(document.pages, start=1):
            page_text = clean_text(raw_page)
            if not page_text:
                continue
            start = 0
            while start < len(page_text):
                end = min(len(page_text), start + self.chunk_size)
                piece = page_text[start:end].strip()
                if piece:
                    chunk_id = hashlib.sha1(
                        f"{document.doc_id}:{page_num}:{idx}:{piece[:64]}".encode("utf-8")
                    ).hexdigest()[:16]
                    chunks.append(
                        Chunk(
                            chunk_id=chunk_id,
                            doc_id=document.doc_id,
                            page=page_num,
                            text=piece,
                            token_count=len(piece.split()),
                        )
                    )
                    idx += 1
                if end >= len(page_text):
                    break
                start += step
        return chunks


class SemanticChunker(Chunker):
    """Paragraph-aware chunker that merges consecutive paragraphs up to max_chars."""

    def __init__(self, max_chars: int = 520) -> None:
        self.max_chars = max_chars

    def split(self, document: Document) -> List[Chunk]:
        chunks: List[Chunk] = []
        idx = 0
        for page_num, raw_page in enumerate(document.pages, start=1):
            page_text = clean_text(raw_page)
            if not page_text:
                continue
            paragraphs = [p.strip() for p in re.split(r"\n{2,}", page_text) if p.strip()]
            buf: List[str] = []
            buf_len = 0
            for para in paragraphs:
                if buf and buf_len + len(para) + 2 > self.max_chars:
                    text = "\n\n".join(buf)
                    chunk_id = hashlib.sha1(
                        f"{document.doc_id}:{page_num}:s{idx}:{text[:64]}".encode("utf-8")
                    ).hexdigest()[:16]
                    chunks.append(
                        Chunk(
                            chunk_id=chunk_id,
                            doc_id=document.doc_id,
                            page=page_num,
                            text=text,
                            token_count=len(text.split()),
                        )
                    )
                    idx += 1
                    buf = [para]
                    buf_len = len(para)
                else:
                    buf.append(para)
                    buf_len += len(para) + 2
            if buf:
                text = "\n\n".join(buf)
                chunk_id = hashlib.sha1(
                    f"{document.doc_id}:{page_num}:s{idx}:{text[:64]}".encode("utf-8")
                ).hexdigest()[:16]
                chunks.append(
                    Chunk(
                        chunk_id=chunk_id,
                        doc_id=document.doc_id,
                        page=page_num,
                        text=text,
                        token_count=len(text.split()),
                    )
                )
                idx += 1
        return chunks