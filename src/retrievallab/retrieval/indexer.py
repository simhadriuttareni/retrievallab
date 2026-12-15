from __future__ import annotations

from pathlib import Path
from typing import List

from retrievallab.ingestion.chunker import Chunk, FixedChunker
from retrievallab.ingestion.loader import DocumentLoader
from retrievallab.retrieval.vector_store import VectorStore


class Indexer:
    """Loads files, chunks them, and upserts into VectorStore."""

    def __init__(self, store: VectorStore | None = None, chunker: FixedChunker | None = None) -> None:
        self.store = store or VectorStore()
        self.chunker = chunker or FixedChunker()
        self.loader = DocumentLoader()

    def index_file(self, path: str | Path) -> int:
        doc = self.loader.load(path)
        chunks: List[Chunk] = self.chunker.split(doc)
        return self.store.upsert(chunks)

    def index_paths(self, paths: List[str | Path]) -> int:
        total = 0
        for p in paths:
            total += self.index_file(p)
        return total