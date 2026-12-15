from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from retrievallab.config import settings
from retrievallab.ingestion.chunker import Chunk
from retrievallab.retrieval.embedder import Embedder


@dataclass
class SearchHit:
    chunk_id: str
    doc_id: str
    page: int
    text: str
    score: float


class VectorStore:
    """
    SQLite-backed hybrid vector + metadata store (no external server required).
    """

    def __init__(self, db_path: Optional[Path] = None, embedder: Optional[Embedder] = None) -> None:
        self.db_path = Path(db_path or settings.sqlite_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.embedder = embedder or Embedder()
        self.create_collection()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def create_collection(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS chunks (
                    chunk_id TEXT PRIMARY KEY,
                    doc_id TEXT NOT NULL,
                    page INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    dense_json TEXT NOT NULL,
                    sparse_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    chunks INTEGER NOT NULL,
                    ingested_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def upsert(self, chunks: List[Chunk]) -> int:
        rows = []
        for c in chunks:
            dense = self.embedder.embed_dense(c.text)
            sparse = self.embedder.embed_sparse(c.text)
            rows.append(
                (
                    c.chunk_id,
                    c.doc_id,
                    c.page,
                    c.text,
                    json.dumps(dense),
                    json.dumps(sparse),
                )
            )
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO chunks (chunk_id, doc_id, page, text, dense_json, sparse_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            by_doc: Dict[str, int] = {}
            for c in chunks:
                by_doc[c.doc_id] = by_doc.get(c.doc_id, 0) + 1
            for doc_id, count in by_doc.items():
                conn.execute(
                    """
                    INSERT INTO documents (doc_id, filename, chunks)
                    VALUES (?, ?, ?)
                    ON CONFLICT(doc_id) DO UPDATE SET chunks = excluded.chunks
                    """,
                    (doc_id, doc_id, count),
                )
            conn.commit()
        return len(rows)

    def search(
        self,
        query: str,
        top_k: int = 5,
        mode: str = "hybrid",
        doc_filter: str | None = None,
    ) -> List[SearchHit]:
        q_dense = self.embedder.embed_dense(query)
        q_sparse = self.embedder.embed_sparse(query)

        with self._connect() as conn:
            if doc_filter:
                rows = conn.execute(
                    "SELECT chunk_id, doc_id, page, text, dense_json, sparse_json FROM chunks WHERE doc_id = ?",
                    (doc_filter,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT chunk_id, doc_id, page, text, dense_json, sparse_json FROM chunks"
                ).fetchall()

        hits: List[SearchHit] = []
        for r in rows:
            doc_dense = json.loads(r["dense_json"])
            doc_sparse = json.loads(r["sparse_json"])
            dense_s = self.embedder.cosine(q_dense, doc_dense)
            sparse_s = self.embedder.sparse_cosine(q_sparse, doc_sparse)
            if mode == "dense":
                score = dense_s
            elif mode == "sparse":
                score = sparse_s
            else:
                score = 0.5 * dense_s + 0.5 * sparse_s
            hits.append(
                SearchHit(
                    chunk_id=r["chunk_id"],
                    doc_id=r["doc_id"],
                    page=int(r["page"]),
                    text=r["text"],
                    score=float(score),
                )
            )
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:top_k]

    def list_documents(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT doc_id, filename, chunks, ingested_at FROM documents ORDER BY ingested_at DESC"
            ).fetchall()
        return [
            {
                "doc_id": r["doc_id"],
                "filename": r["filename"],
                "chunks": int(r["chunks"]),
                "ingested_at": r["ingested_at"],
            }
            for r in rows
        ]

    def corpus_stats(self) -> Dict[str, Any]:
        with self._connect() as conn:
            doc_count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            chunk_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            last_row = conn.execute(
                "SELECT MAX(ingested_at) FROM documents"
            ).fetchone()[0]
        return {
            "documents": int(doc_count),
            "chunks": int(chunk_count),
            "dense_dim": self.embedder.dim,
            "last_ingested": last_row,
        }