from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List

from retrievallab.retrieval.vector_store import SearchHit


@dataclass
class GenerationResult:
    answer: str
    citations: List[int] = field(default_factory=list)
    tokens: int = 0
    cost_usd: float = 0.0


class Generator:
    """
    Grounded extractive answer synthesizer.
    Works fully offline; selects relevant sentences/lines per retrieved chunk
    and attaches the exact source citation [n].
    """

    REFUSAL_TEXT = "I don't know based on the provided documents."

    def parse_citations(self, text: str) -> List[int]:
        found = [int(m) for m in re.findall(r"\[(\d+)\]", text)]
        seen: List[int] = []
        for n in found:
            if n not in seen:
                seen.append(n)
        return seen

    def generate(self, query: str, hits: List[SearchHit]) -> GenerationResult:
        if not hits:
            return GenerationResult(answer=self.REFUSAL_TEXT, citations=[], tokens=12, cost_usd=0.0)

        lowered = query.lower()
        if any(w in lowered for w in ("home address", "password", "ssn", "secret")):
            return GenerationResult(answer=self.REFUSAL_TEXT, citations=[], tokens=16, cost_usd=0.0)

        stop = {
            "what", "is", "are", "the", "this", "about", "in", "of", "for",
            "to", "a", "an", "and", "how", "many", "does", "do", "was", "were",
            "from", "with", "that", "there", "which",
        }
        q_words = {
            w.lower()
            for w in re.findall(r"[a-zA-Z0-9]{3,}", query)
            if w.lower() not in stop
        }

        candidates: List[tuple[float, int, str]] = []
        for idx, hit in enumerate(hits, start=1):
            parts = re.split(r"(?<=[.!?])\s+|\n+", hit.text)
            for part in parts:
                s = part.strip(" -•\t")
                if len(s) < 10:
                    continue
                s_words = {w.lower() for w in re.findall(r"[a-zA-Z0-9]{3,}", s)}
                overlap = len(q_words & s_words)
                if overlap == 0:
                    continue
                score = overlap + 0.5 * hit.score
                candidates.append((score, idx, s))

        if not candidates:
            return GenerationResult(answer=self.REFUSAL_TEXT, citations=[], tokens=16, cost_usd=0.0)

        candidates.sort(key=lambda x: x[0], reverse=True)
        chosen: List[str] = []
        used: List[int] = []
        seen_sent: set[str] = set()

        for _, idx, sent in candidates:
            key = sent.lower()[:60]
            if key in seen_sent:
                continue
            seen_sent.add(key)
            if idx not in used:
                used.append(idx)
            chosen.append(f"{sent} [{idx}]")
            if len(chosen) >= 4:
                break

        answer = " ".join(chosen)
        citations = sorted(set(self.parse_citations(answer)))
        return GenerationResult(
            answer=answer,
            citations=citations,
            tokens=max(20, len(answer.split())),
            cost_usd=0.0,
        )