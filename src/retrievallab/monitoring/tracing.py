from __future__ import annotations

from typing import Dict, List


class Tracer:
    """In-memory telemetry recorder for latency, tokens, and estimated cost."""

    def __init__(self) -> None:
        self.events: List[Dict[str, float | int | str]] = []

    def trace(self, name: str, latency_ms: float, tokens: int = 0, cost_usd: float = 0.0) -> None:
        self.events.append(
            {
                "name": name,
                "latency_ms": latency_ms,
                "tokens": tokens,
                "cost_usd": cost_usd,
            }
        )

    def estimate_cost(self, tokens: int, price_per_1k: float = 0.0) -> float:
        return round((tokens / 1000.0) * price_per_1k, 6)

    def summary(self) -> Dict[str, float]:
        if not self.events:
            return {"count": 0, "avg_latency_ms": 0.0, "total_tokens": 0, "total_cost_usd": 0.0}
        count = len(self.events)
        lat = sum(float(e["latency_ms"]) for e in self.events) / count
        toks = sum(int(e["tokens"]) for e in self.events)
        cost = sum(float(e["cost_usd"]) for e in self.events)
        return {
            "count": count,
            "avg_latency_ms": round(lat, 2),
            "total_tokens": toks,
            "total_cost_usd": round(cost, 6),
        }