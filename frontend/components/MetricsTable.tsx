"use client";

import type { EvalReport } from "@/lib/api";

export default function MetricsTable({ report }: { report: EvalReport }) {
  function fmtCI(ci: [number, number] | null | undefined) {
    if (!ci) return "—";
    return `[${ci[0].toFixed(3)}, ${ci[1].toFixed(3)}]`;
  }
  function fmt(n: number | null | undefined, digits = 3) {
    return n === null || n === undefined ? "—" : n.toFixed(digits);
  }

  return (
    <>
      <div className="card-header">
        <h2 className="card-title">Retrieval Ablation Matrix</h2>
        <span className="badge">
          k = {report.k} · n = {report.n_questions} questions
        </span>
      </div>

      <div style={{ overflowX: "auto" }}>
        <table>
          <thead>
            <tr>
              <th>Setup</th>
              <th>recall@{report.k}</th>
              <th>95% CI</th>
              <th>faithfulness</th>
              <th>refusal acc.</th>
              <th className="num">p95 latency</th>
            </tr>
          </thead>
          <tbody>
            {report.rows.map((r) => (
              <tr key={r.config}>
                <td><strong>{r.config}</strong></td>
                <td>
                  <span className="bar-wrap">
                    <span
                      className="bar-fill"
                      style={{ width: `${Math.min(100, Math.max(0, r.recall_at_k * 100))}%` }}
                    />
                  </span>
                  {fmt(r.recall_at_k)}
                </td>
                <td>{fmtCI(r.recall_ci)}</td>
                <td>{fmt(r.faithfulness)}</td>
                <td>{fmt(r.refusal_accuracy)}</td>
                <td className="num">
                  {r.p95_latency_ms === null ? "—" : `${r.p95_latency_ms.toFixed(0)} ms`}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}