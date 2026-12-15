from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from evals.metrics import (
    confidence_interval,
    faithfulness,
    p95,
    recall_at_k,
    refusal_accuracy,
)
from retrievallab.config import settings
from retrievallab.generation.pipeline import RAGPipeline
from retrievallab.retrieval.reranker import Reranker
from retrievallab.retrieval.retriever import Retriever
from retrievallab.retrieval.vector_store import VectorStore

SETUPS = [
    ("dense", "dense", False),
    ("sparse", "sparse", False),
    ("hybrid", "hybrid", False),
    ("dense_rerank", "dense", True),
    ("hybrid_rerank", "hybrid", True),
]


def load_testset(path: Path | None = None) -> List[Dict[str, Any]]:
    p = path or settings.eval_testset_path
    if not p.exists():
        return []
    return json.loads(p.read_text(encoding="utf-8"))


def run_config(
    testset: List[Dict[str, Any]],
    name: str,
    mode: str,
    rerank: bool,
    k: int = 5,
) -> Dict[str, Any]:
    store = VectorStore()
    retriever = Retriever(store=store)
    reranker = Reranker()
    pipeline = RAGPipeline(retriever=retriever, reranker=reranker)

    recalls: List[float] = []
    faiths: List[float] = []
    refusals: List[float] = []
    latencies: List[float] = []

    for item in testset:
        q = item["question"]
        hits = retriever.retrieve(q, k=k, mode=mode)
        if rerank and hits:
            hits = reranker.rerank(q, hits, top_k=k)
        doc_pages = [(h.doc_id, h.page) for h in hits]
        if item.get("answerable", True) and item.get("source_document") and item.get("source_page"):
            recalls.append(
                recall_at_k(doc_pages, item["source_document"], int(item["source_page"]), k=k)
            )
        res = pipeline.answer(q, mode=mode, rerank=rerank)
        latencies.append(float(res["latency_ms"]))
        src_texts = [s["text"] for s in res["sources"]]
        is_refusal = "don't know" in res["answer"].lower()
        refusals.append(refusal_accuracy(is_refusal, bool(item.get("answerable", True))))
        if item.get("answerable", True):
            faiths.append(faithfulness(res["answer"], src_texts))

    recall_mean = round(sum(recalls) / len(recalls), 4) if recalls else 0.0
    recall_ci = confidence_interval(recalls) if recalls else (0.0, 0.0)
    faith_mean = round(sum(faiths) / len(faiths), 4) if faiths else None
    refusal_mean = round(sum(refusals) / len(refusals), 4) if refusals else None

    return {
        "config": name,
        "recall_at_k": recall_mean,
        "recall_ci": list(recall_ci),
        "faithfulness": faith_mean,
        "refusal_accuracy": refusal_mean,
        "p95_latency_ms": p95(latencies),
    }


def write_results(report: Dict[str, Any]) -> None:
    settings.eval_results_json.parent.mkdir(parents=True, exist_ok=True)
    settings.frontend_eval_json.parent.mkdir(parents=True, exist_ok=True)

    text_json = json.dumps(report, indent=2)
    settings.eval_results_json.write_text(text_json, encoding="utf-8")
    settings.frontend_eval_json.write_text(text_json, encoding="utf-8")

    lines = [
        f"# RetrievalLab Evaluation (k={report['k']}, n={report['n_questions']})",
        "",
        "| Setup | recall@k | 95% CI | faithfulness | refusal acc. | p95 latency |",
        "|---|---|---|---|---|---|",
    ]
    for r in report["rows"]:
        ci = r["recall_ci"]
        lines.append(
            f"| {r['config']} | {r['recall_at_k']:.3f} | [{ci[0]:.3f}, {ci[1]:.3f}] | "
            f"{r['faithfulness'] if r['faithfulness'] is not None else '—'} | "
            f"{r['refusal_accuracy'] if r['refusal_accuracy'] is not None else '—'} | "
            f"{r['p95_latency_ms']} ms |"
        )
    settings.eval_results_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    testset = load_testset()
    rows = [run_config(testset, name, mode, rerank) for name, mode, rerank in SETUPS]
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "k": settings.top_k,
        "n_questions": len(testset),
        "rows": rows,
    }
    write_results(report)
    print(f"Wrote evaluation report ({len(rows)} setups, {len(testset)} questions).")


if __name__ == "__main__":
    main()