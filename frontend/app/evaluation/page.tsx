"use client";

import { useEffect, useState } from "react";
import MetricsTable from "@/components/MetricsTable";
import type { EvalReport } from "@/lib/api";

export default function EvaluationPage() {
  const [report, setReport] = useState<EvalReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/eval-results.json")
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((data) => {
        if (!data || !Array.isArray(data.rows) || data.rows.length === 0) {
          throw new Error("eval-results.json is empty — run evals/run_eval.py first.");
        }
        setReport(data as EvalReport);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load results"));
  }, []);

  return (
    <div className="page">
      <div className="hero">
        <h1>Evaluation & Ablations</h1>
        <p>
          Reproducible retrieval benchmarks across dense, sparse, hybrid, and reranked pipelines, reporting bootstrap 95% confidence intervals.
        </p>
      </div>

      <div className="card">
        {error && <div className="alert info">{error}</div>}
        {!error && !report && <div className="skeleton" style={{ height: 140 }} />}
        {report && <MetricsTable report={report} />}
      </div>
    </div>
  );
}