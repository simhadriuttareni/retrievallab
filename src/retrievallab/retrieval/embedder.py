from __future__ import annotations

import hashlib
import math
import re
from typing import Dict, List, Tuple

import numpy as np

from retrievallab.config import settings


_TOKEN_RE = re.compile(r"[a-zA-Z0-9_]{2,}")


class Embedder:
    """
    Provides deterministic dense vectors and sparse BM25-style term frequencies.
    Works 100% offline with zero external API calls by default.
    """

    def __init__(self, dim: int | None = None) -> None:
        self.dim = dim or settings.dense_dim

    def _tokens(self, text: str) -> List[str]:
        return [t.lower() for t in _TOKEN_RE.findall(text or "")]

    def embed_dense(self, text: str) -> List[float]:
        vec = np.zeros(self.dim, dtype=np.float32)
        tokens = self._tokens(text)
        if not tokens:
            return vec.tolist()
        for tok in tokens:
            h = int(hashlib.blake2b(tok.encode("utf-8"), digest_size=8).hexdigest(), 16)
            idx = h % self.dim
            sign = 1.0 if ((h >> 16) & 1) == 0 else -1.0
            vec[idx] += sign
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        return vec.tolist()

    def embed_sparse(self, text: str) -> Dict[str, float]:
        tokens = self._tokens(text)
        tf: Dict[str, float] = {}
        for t in tokens:
            tf[t] = tf.get(t, 0.0) + 1.0
        length = max(1, len(tokens))
        return {k: v / length for k, v in tf.items()}

    @staticmethod
    def cosine(a: List[float], b: List[float]) -> float:
        if not a or not b:
            return 0.0
        va, vb = np.asarray(a, dtype=np.float32), np.asarray(b, dtype=np.float32)
        denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
        return float(np.dot(va, vb) / denom) if denom else 0.0

    @staticmethod
    def sparse_cosine(a: Dict[str, float], b: Dict[str, float]) -> float:
        if not a or not b:
            return 0.0
        common = set(a.keys()) & set(b.keys())
        dot = sum(a[k] * b[k] for k in common)
        na = math.sqrt(sum(v * v for v in a.values()))
        nb = math.sqrt(sum(v * v for v in b.values()))
        return float(dot / (na * nb)) if na and nb else 0.0