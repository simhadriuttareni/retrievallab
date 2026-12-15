"use client";

import { useState } from "react";
import type { SearchMode, DocumentInfo } from "@/lib/api";

interface Props {
  onAsk: (
    question: string,
    mode: SearchMode,
    rerank: boolean,
    docId: string | null
  ) => void;
  loading: boolean;
  documents: DocumentInfo[];
}

const MODES: { id: SearchMode; label: string }[] = [
  { id: "dense", label: "Dense" },
  { id: "sparse", label: "Sparse" },
  { id: "hybrid", label: "Hybrid" },
];

const SAMPLES = [
  "What was the company's revenue in fiscal 2023?",
  "What are the main risk factors described in the filing?",
  "Who is the CEO's home address?",
];

export default function QueryForm({ onAsk, loading, documents }: Props) {
  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<SearchMode>("hybrid");
  const [rerank, setRerank] = useState(true);
  const [docId, setDocId] = useState<string>("");

  function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const q = question.trim();
    if (!q || loading) return;
    onAsk(q, mode, rerank, docId || null);
  }

  return (
    <form className="card" onSubmit={submit}>
      <div className="card-header">
        <h2 className="card-title">2. Ask the Corpus</h2>
        <span className="badge">Retrieval → Rerank → Grounded Answer</span>
      </div>

      <label className="field-label" htmlFor="question">
        Question
      </label>
      <textarea
        id="question"
        value={question}
        onChange={(e) => setQuestion(e.target.value)}
        placeholder="Ask a factual question over your indexed documents…"
      />

      <div
        style={{
          display: "flex",
          gap: "0.4rem",
          flexWrap: "wrap",
          marginTop: "0.55rem",
        }}
      >
        {SAMPLES.map((s) => (
          <button
            key={s}
            type="button"
            className="btn-secondary"
            style={{ fontSize: "0.75rem", padding: "0.28rem 0.6rem" }}
            onClick={() => setQuestion(s)}
          >
            {s.length > 42 ? s.slice(0, 42) + "…" : s}
          </button>
        ))}
      </div>

      <div className="controls-row">
        <div>
          <label className="field-label">Retrieval Mode</label>
          <div className="segmented" role="group" aria-label="Retrieval mode">
            {MODES.map((m) => (
              <button
                key={m.id}
                type="button"
                className={mode === m.id ? "active" : ""}
                onClick={() => setMode(m.id)}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>

        <div style={{ minWidth: 190 }}>
          <label className="field-label" htmlFor="doc-filter">
            Search within
          </label>
          <select
            id="doc-filter"
            value={docId}
            onChange={(e) => setDocId(e.target.value)}
            style={{
              width: "100%",
              padding: "0.5rem 0.65rem",
              borderRadius: "8px",
              border: "1px solid var(--border)",
              background: "var(--surface)",
              fontSize: "0.86rem",
              color: "var(--fg)",
            }}
          >
            <option value="">All documents ({documents.length})</option>
            {documents.map((d) => (
              <option key={d.doc_id} value={d.doc_id}>
                {d.filename} ({d.chunks} chunks)
              </option>
            ))}
          </select>
        </div>

        <label
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "0.45rem",
            fontSize: "0.86rem",
            fontWeight: 500,
            color: "var(--fg-secondary)",
            cursor: "pointer",
          }}
        >
          <input
            type="checkbox"
            checked={rerank}
            onChange={(e) => setRerank(e.target.checked)}
          />
          Cross-encoder rerank
        </label>

        <button
          className="btn-primary"
          type="submit"
          disabled={loading || !question.trim()}
        >
          {loading ? "Retrieving…" : "Run Query →"}
        </button>
      </div>
    </form>
  );
}