from __future__ import annotations

import time
from typing import Any, Dict, List

from retrievallab.config import settings
from retrievallab.generation.generator import Generator
from retrievallab.retrieval.reranker import Reranker
from retrievallab.retrieval.retriever import Retriever


class RAGPipeline:
    """End-to-end retrieval → optional rerank → grounded generation."""

    def __init__(
        self,
        retriever: Retriever | None = None,
        reranker: Reranker | None = None,
        generator: Generator | None = None,
    ) -> None:
        self.retriever = retriever or Retriever()
        self.reranker = reranker or Reranker()
        self.generator = generator or Generator()

    def answer(
        self,
        question: str,
        mode: str = "hybrid",
        rerank: bool = True,
        doc_filter: str | None = None,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        hits = self.retriever.retrieve(question, k=settings.top_k, mode=mode, doc_filter=doc_filter)
        if rerank and hits:
            hits = self.reranker.rerank(question, hits, top_k=settings.top_k)
        gen = self.generator.generate(question, hits)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        sources: List[Dict[str, Any]] = [
            {
                "chunk_id": h.chunk_id,
                "doc_id": h.doc_id,
                "page": h.page,
                "text": h.text,
                "score": round(h.score, 5),
            }
            for h in hits
        ]

        return {
            "answer": gen.answer,
            "sources": sources,
            "citations": gen.citations,
            "latency_ms": round(elapsed_ms, 2),
            "tokens": gen.tokens,
            "cost_usd": gen.cost_usd,
            "trace": {
                "candidate_count": len(hits),
                "returned_count": len(sources),
                "rerank_applied": bool(rerank),
                "mode": mode,
                "duration_ms": round(elapsed_ms, 2),
            },
        }