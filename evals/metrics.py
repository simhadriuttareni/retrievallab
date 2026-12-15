from __future__ import annotations

import random
from typing import Callable, List, Sequence, Tuple


def recall_at_k(
    retrieved_doc_pages: Sequence[Tuple[str, int]],
    expected_doc: str,
    expected_page: int,
    k: int = 5,
) -> float:
    top = retrieved_doc_pages[:k]
    for doc_id, page in top:
        if doc_id == expected_doc and abs(int(page) - int(expected_page)) <= 1:
            return 1.0
    return 0.0


def faithfulness(answer: str, sources: Sequence[str]) -> float:
    if not answer or not sources:
        return 0.0
    ans_tokens = {w.lower() for w in answer.split() if len(w) > 3}
    if not ans_tokens:
        return 1.0
    src_tokens = {w.lower() for s in sources for w in s.split() if len(w) > 3}
    if not src_tokens:
        return 0.0
    return round(len(ans_tokens & src_tokens) / len(ans_tokens), 4)


def refusal_accuracy(is_refusal: bool, answerable: bool) -> float:
    expected_refusal = not answerable
    return 1.0 if bool(is_refusal) == expected_refusal else 0.0


def confidence_interval(
    values: Sequence[float],
    n_boot: int = 1000,
    alpha: float = 0.05,
    seed: int = 42,
) -> Tuple[float, float]:
    if not values:
        return (0.0, 0.0)
    rng = random.Random(seed)
    n = len(values)
    means = []
    for _ in range(n_boot):
        sample = [values[rng.randrange(n)] for _ in range(n)]
        means.append(sum(sample) / n)
    means.sort()
    lo = means[int((alpha / 2) * n_boot)]
    hi = means[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]
    return (round(lo, 4), round(hi, 4))


def paired_test(
    a: Sequence[float],
    b: Sequence[float],
    n_boot: int = 1000,
    alpha: float = 0.05,
    seed: int = 42,
) -> Tuple[float, Tuple[float, float]]:
    """Paired bootstrap on delta = mean(a) - mean(b)."""
    n = min(len(a), len(b))
    if n == 0:
        return (0.0, (0.0, 0.0))
    deltas = [a[i] - b[i] for i in range(n)]
    observed = sum(deltas) / n
    rng = random.Random(seed)
    boot = []
    for _ in range(n_boot):
        sample = [deltas[rng.randrange(n)] for _ in range(n)]
        boot.append(sum(sample) / n)
    boot.sort()
    lo = boot[int((alpha / 2) * n_boot)]
    hi = boot[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]
    return (round(observed, 4), (round(lo, 4), round(hi, 4)))


def p95(latencies_ms: Sequence[float]) -> float:
    if not latencies_ms:
        return 0.0
    s = sorted(latencies_ms)
    idx = int(0.95 * (len(s) - 1))
    return round(float(s[idx]), 2)