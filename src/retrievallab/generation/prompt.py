from __future__ import annotations

from typing import List

from retrievallab.retrieval.vector_store import SearchHit


SYSTEM_PROMPT = """You are RetrievalLab's grounded assistant.
Answer ONLY using the numbered context below. Cite sources inline as [1], [2], etc.
If the context does not contain the answer, reply exactly: "I don't know based on the provided documents."
"""


def build_prompt(query: str, hits: List[SearchHit]) -> str:
    blocks = []
    for i, h in enumerate(hits, start=1):
        blocks.append(f"[{i}] ({h.doc_id}, page {h.page})\n{h.text}")
    context = "\n\n".join(blocks) if blocks else "(no context retrieved)"
    return f"{SYSTEM_PROMPT}\nContext:\n{context}\n\nQuestion: {query}\nAnswer:"