# RetrievalLab — Evaluation-First Hybrid RAG System

**Live Demo:** https://retrievallab.vercel.app/  
**API Docs (Swagger):** https://retrievallab.onrender.com/docs  
**Backend Health:** https://retrievallab.onrender.com/health

RetrievalLab is an evaluation-first Retrieval-Augmented Generation (RAG) workbench. Unlike standard "chat with your PDF" demos, it measures retrieval quality across multiple retrieval setups (`dense`, `sparse`, `hybrid`, with/without reranking) using recall@k, bootstrap 95% confidence intervals, faithfulness, refusal accuracy, and p95 latency.

## Why this project exists

Most RAG prototypes stop at a chat box. This project treats RAG as a measurable engineering system:

- **Auditable citations:** every claim maps to `[1]`, `[2]` with source filename, page number, chunk text, and score.
- **Per-document scoping:** restrict retrieval to a specific document to prevent cross-document bleed.
- **Controlled ablations:** compare 5 retrieval setups on the same benchmark.
- **Explicit refusal:** returns `"I don't know based on the provided documents."` when evidence is missing, scored via refusal accuracy.
- **Zero-cost local default:** deterministic dense/sparse embeddings + SQLite + hybrid Reciprocal Rank Fusion (RRF) work offline without API keys.

## Live Demo

1. Open **https://retrievallab.vercel.app/**
2. Click **⚡ Load Sample Corpus** (first request may take ~30–50s if the free Render backend is waking from idle).
3. Choose a document in **Search within** (e.g. `acme_annual_report_2023.txt`) and ask:
   - `What was Acme Corp's revenue in fiscal year 2023?`
4. Inspect the **Pipeline Trace**, **Grounded Answer** citations, **Latency/Tokens/Cost/Sources**, and **Retrieved Context**.
5. Open **`/evaluation`** to view the 5-setup ablation matrix.

## Features

| Area | What is implemented |
|---|---|
| Ingestion | PDF (`pypdf`), TXT, Markdown upload, cleaning, page-preserving chunking (`FixedChunker`, `SemanticChunker`), sample corpus endpoint |
| Retrieval | Dense hashing embeddings (256-d), sparse term-frequency vectors, hybrid RRF fusion, query-passage reranker, per-document `doc_id` filter |
| Generation | Grounded extractive answer synthesis with inline `[n]` citations and explicit refusal path |
| API | FastAPI: `GET /`, `/health`, `/stats`, `/documents`; `POST /ingest`, `/ingest/sample`, `/query`; Swagger at `/docs` |
| Telemetry | Per-query latency (ms), tokens, cost/query, source count, pipeline trace, p95 latency in evals |
| Rate limiting | Per-IP sliding window + global daily cap, proxy-aware `X-Forwarded-For` parsing |
| Frontend | Next.js 16 App Router, dynamic RAG workspace, document filter, citation chips, evaluation table with CI |
| Evaluation | 5 setups (`dense`, `sparse`, `hybrid`, `dense_rerank`, `hybrid_rerank`), recall@k with bootstrap 95% CI, faithfulness, refusal accuracy, p95 latency |
| CI / Ops | GitHub Actions (`pytest` + `npm run build`), Dockerfile, `.dockerignore`, `.env.example` |

## Architecture

```text
frontend/ (Next.js 16 + React 19)  ──►  POST /query, POST /ingest, GET /stats
        │
        ▼
src/retrievallab/ (FastAPI)
  ├── ingestion/   loader → cleaner → chunker (page-preserving)
  ├── retrieval/   embedder (dense+sparse) → SQLite store → retriever (RRF) → reranker
  ├── generation/  prompt → generator (cited answer + refusal) → pipeline
  ├── api/         routes, schemas, rate limit
  └── monitoring/  tracer
        │
        ▼
data/retrievallab.db  (SQLite: chunks + documents metadata)
