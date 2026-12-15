"use client";

import type { Source } from "@/lib/api";

interface Props {
  sources: Source[];
  activeIndex: number | null;
}

export default function SourceList({ sources, activeIndex }: Props) {
  return (
    <div className="card">
      <div className="card-header">
        <h2 className="card-title">Retrieved Context ({sources.length})</h2>
        <span className="badge">Click citation chips to inspect</span>
      </div>

      {sources.length === 0 && <p style={{ color: "var(--muted)", margin: 0 }}>No chunks returned.</p>}

      {sources.map((s, i) => (
        <div
          key={s.chunk_id ?? i}
          id={`source-${i}`}
          className={`source-item ${activeIndex === i ? "highlight" : ""}`}
        >
          <div className="source-meta">
            <span>
              <strong>[{i + 1}]</strong> {s.doc_id} · Page {s.page}
            </span>
            <span>score {s.score.toFixed(4)}</span>
          </div>
          <pre className="source-text">{s.text}</pre>
        </div>
      ))}
    </div>
  );
}