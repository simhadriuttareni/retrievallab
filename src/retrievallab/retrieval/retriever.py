from __future__ import annotations

from typing import List

from retrievallab.config import settings
from retrievallab.retrieval.vector_store import SearchHit, VectorStore


class Retriever:
    """Retrieves chunks using dense, sparse, or hybrid RRF fusion."""

    def __init__(self, store: VectorStore | None = None) -> None:
        self.store = store or VectorStore()

    def fuse(self, dense_hits: List[SearchHit], sparse_hits: List[SearchHit]) -> List[SearchHit]:
        rrf: dict[str, float] = {}
        by_id: dict[str, SearchHit] = {}
        k = 60.0

        for rank, hit in enumerate(dense_hits, start=1):
            rrf[hit.chunk_id] = rrf.get(hit.chunk_id, 0.0) + 1.0 / (k + rank)
            by_id[hit.chunk_id] = hit
        for rank, hit in enumerate(sparse_hits, start=1):
            rrf[hit.chunk_id] = rrf.get(hit.chunk_id, 0.0) + 1.0 / (k + rank)
            by_id.setdefault(hit.chunk_id, hit)

        fused = []
        for cid, score in sorted(rrf.items(), key=lambda x: x[1], reverse=True):
            base = by_id[cid]
            fused.append(
                SearchHit(
                    chunk_id=base.chunk_id,
                    doc_id=base.doc_id,
                    page=base.page,
                    text=base.text,
                    score=score,
                )
            )
        return fused

    def retrieve(
        self,
        query: str,
        k: int | None = None,
        mode: str = "hybrid",
        doc_filter: str | None = None,
    ) -> List[SearchHit]:
        top_k = k or settings.top_k
        cand_k = settings.candidate_k
        if mode == "hybrid":
            dense = self.store.search(query, top_k=cand_k, mode="dense", doc_filter=doc_filter)
            sparse = self.store.search(query, top_k=cand_k, mode="sparse", doc_filter=doc_filter)
            return self.fuse(dense, sparse)[:top_k]
        return self.store.search(query, top_k=top_k, mode=mode, doc_filter=doc_filter)