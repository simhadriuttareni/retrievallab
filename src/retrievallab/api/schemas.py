from __future__ import annotations

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1)
    mode: Literal["dense", "sparse", "hybrid"] = "hybrid"
    rerank: bool = True
    doc_id: Optional[str] = None


class Source(BaseModel):
    chunk_id: str
    doc_id: str
    page: int
    text: str
    score: float


class PipelineTrace(BaseModel):
    candidate_count: int
    returned_count: int
    rerank_applied: bool
    mode: str
    duration_ms: float


class QueryResponse(BaseModel):
    answer: str
    sources: List[Source]
    citations: List[int]
    latency_ms: float
    tokens: int
    cost_usd: float
    trace: Optional[PipelineTrace] = None


class CorpusStatsResponse(BaseModel):
    documents: int
    chunks: int
    dense_dim: int
    last_ingested: Optional[str] = None


class IngestFileResult(BaseModel):
    name: str
    size: int
    chunks: int