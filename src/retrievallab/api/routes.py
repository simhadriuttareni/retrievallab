from __future__ import annotations

import tempfile
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Deque, Dict, List

from fastapi import APIRouter, File, HTTPException, Request, UploadFile

from retrievallab.api.schemas import (
    CorpusStatsResponse,
    IngestFileResult,
    QueryRequest,
    QueryResponse,
)
from retrievallab.config import settings
from retrievallab.generation.pipeline import RAGPipeline
from retrievallab.retrieval.indexer import Indexer
from retrievallab.retrieval.vector_store import VectorStore

router = APIRouter()

_store = VectorStore()
_indexer = Indexer(store=_store)
_pipeline = RAGPipeline()

_ip_hits: Dict[str, Deque[float]] = defaultdict(deque)
_daily_count = 0
_daily_date = datetime.now(timezone.utc).date()

SAMPLE_DOC = """Acme Corp Fiscal Year 2023 Annual Report

Revenue: Acme Corp reported total revenue of $4.82 billion in fiscal year 2023, an increase of 14% compared to $4.23 billion in fiscal year 2022.

Risk Factors: The company faces supply chain concentration risk because 62% of hardware components are sourced from a single region. Currency fluctuations also affect international margins.

Operations: Headquartered in Austin, Texas, Acme Corp operates 14 distribution centers and employs 9,400 people globally.

Security Policy: Employee passwords, SSNs, and personal home addresses are never published in public filings.
"""


def _client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit(request: Request) -> None:
    global _daily_count, _daily_date
    today = datetime.now(timezone.utc).date()
    if today != _daily_date:
        _daily_date = today
        _daily_count = 0

    if _daily_count >= settings.daily_global_cap:
        raise HTTPException(status_code=429, detail="Daily global query cap reached.")

    ip = _client_ip(request)
    now = time.time()
    window = _ip_hits[ip]
    while window and now - window[0] > 60.0:
        window.popleft()
    if len(window) >= settings.rate_limit_per_min:
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Try again shortly.")
    window.append(now)
    _daily_count += 1


@router.get("/")
def root() -> dict:
    return {
        "app": settings.app_name,
        "status": "running",
        "docs": "/docs",
        "health": "/health",
        "stats": "/stats",
        "documents": "/documents",
        "ingest": "POST /ingest",
        "sample_ingest": "POST /ingest/sample",
        "query": "POST /query",
    }


@router.get("/health")
def health() -> dict:
    stats = _store.corpus_stats()
    return {"status": "ok", "documents": stats["documents"], "chunks": stats["chunks"]}


@router.get("/stats", response_model=CorpusStatsResponse)
def stats() -> CorpusStatsResponse:
    s = _store.corpus_stats()
    return CorpusStatsResponse(**s)


@router.get("/documents")
def list_documents() -> dict:
    return {"documents": _store.list_documents()}


@router.post("/ingest/sample")
def ingest_sample() -> dict:
    with tempfile.TemporaryDirectory() as tmpdir:
        p = Path(tmpdir) / "acme_annual_report_2023.txt"
        p.write_text(SAMPLE_DOC, encoding="utf-8")
        chunks = _indexer.index_file(p)
    return {
        "files": [
            {
                "name": "acme_annual_report_2023.txt",
                "size": len(SAMPLE_DOC.encode("utf-8")),
                "chunks": chunks,
            }
        ]
    }


@router.post("/ingest")
async def ingest(files: List[UploadFile] = File(...)) -> dict:
    results: List[IngestFileResult] = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for upload in files:
            suffix = Path(upload.filename or "file.txt").suffix or ".txt"
            tmp_path = Path(tmpdir) / f"{Path(upload.filename or 'doc').stem}{suffix}"
            content = await upload.read()
            tmp_path.write_bytes(content)
            try:
                chunk_count = _indexer.index_file(tmp_path)
                results.append(
                    IngestFileResult(
                        name=upload.filename or tmp_path.name,
                        size=len(content),
                        chunks=chunk_count,
                    )
                )
            except Exception as exc:
                raise HTTPException(status_code=400, detail=f"Failed to ingest {upload.filename}: {exc}")
    return {"files": [r.model_dump() for r in results]}


@router.post("/query", response_model=QueryResponse)
def query(payload: QueryRequest, request: Request) -> QueryResponse:
    rate_limit(request)
    result = _pipeline.answer(
        question=payload.question,
        mode=payload.mode,
        rerank=payload.rerank,
        doc_filter=payload.doc_id,
    )
    return QueryResponse(**result)