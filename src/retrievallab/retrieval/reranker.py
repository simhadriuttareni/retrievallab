from __future__ import annotations

import re
from typing import List

from retrievallab.retrieval.vector_store import SearchHit

_TOKEN_RE = re.compile(r"[a-zA-Z0-9_]{2,}")


class Reranker:
    """Lightweight query-passage overlap reranker (zero external model download)."""

    def _terms(self, text: str) -> set[str]:
        return {t.lower() for t in _TOKEN_RE.findall(text or "")}

    def rerank(self, query: str, hits: List[SearchHit], top_k: int | None = None) -> List[SearchHit]:
        q_terms = self._terms(query)
        scored = []
        for h in hits:
            h_terms = self._terms(h.text)
            overlap = len(q_terms & h_terms) / max(1, len(q_terms))
            combined = 0.7 * overlap + 0.3 * h.score
            scored.append(
                SearchHit(
                    chunk_id=h.chunk_id,
                    doc_id=h.doc_id,
                    page=h.page,
                    text=h.text,
                    score=float(combined),
                )
            )
        scored.sort(key=lambda x: x.score, reverse=True)
        return scored[: top_k or len(scored)]