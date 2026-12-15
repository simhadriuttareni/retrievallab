"use client";

import { useRef, useState } from "react";
import {
  uploadDocuments,
  ingestSample,
  type IngestedFile,
  type CorpusStats,
} from "@/lib/api";

interface Props {
  onUploaded: (files: IngestedFile[]) => void;
  onRefresh: () => void;
  stats: CorpusStats;
}

export default function UploadPanel({ onUploaded, onRefresh, stats }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [files, setFiles] = useState<IngestedFile[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  async function handleFiles(selected: FileList | null) {
    if (!selected || selected.length === 0) return;
    const arr = Array.from(selected);
    setBusy(true);
    setErr(null);
    setFiles(arr.map((f) => ({ name: f.name, size: f.size, status: "queued" })));

    const results = await uploadDocuments(arr, (updated) => {
      setFiles((prev) => {
        const map = new Map(prev.map((p) => [p.name, p]));
        map.set(updated.name, updated);
        return Array.from(map.values());
      });
    });

    setFiles(results);
    setBusy(false);

    const failed = results.find((r) => r.status === "error");
    if (failed) setErr(failed.message ?? "Upload failed");

    onUploaded(results);
    if (inputRef.current) inputRef.current.value = "";
  }

  async function handleSample() {
    setBusy(true);
    setErr(null);
    try {
      const results = await ingestSample();
      setFiles(results);
      onUploaded(results);
    } catch (e) {
      const msg = e instanceof Error ? e.message : "Failed";
      setErr(msg);
      setFiles([
        {
          name: "sample_corpus",
          size: 0,
          status: "error",
          message: msg,
        },
      ]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card">
      <div className="card-header">
        <h2 className="card-title">1. Ingest Documents</h2>
        <span className="badge">
          {stats.documents} docs · {stats.chunks} chunks
        </span>
      </div>

      <div
        className={`dropzone ${dragging ? "dragging" : ""}`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
      >
        <div className="dropzone-icon">📄</div>
        <div className="dropzone-title">
          {busy ? "Indexing documents…" : "Drop PDF, TXT, or Markdown files here"}
        </div>
        <div className="dropzone-sub">
          or click to browse — chunks, embeds, and upserts automatically
        </div>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".pdf,.txt,.md,.markdown"
          style={{ display: "none" }}
          onChange={(e) => handleFiles(e.target.files)}
        />
      </div>

      <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.65rem" }}>
        <button
          type="button"
          className="btn-secondary"
          style={{ flex: 1, justifyContent: "center" }}
          onClick={handleSample}
          disabled={busy}
        >
          {busy ? "Working…" : "⚡ Load Sample Corpus"}
        </button>
        <button
          type="button"
          className="btn-secondary"
          onClick={onRefresh}
          title="Refresh corpus stats from backend"
          disabled={busy}
        >
          ↻
        </button>
      </div>

      {err && (
        <div className="alert error" style={{ marginTop: "0.6rem" }}>
          {err}
        </div>
      )}

      {files.length > 0 && (
        <div className="file-list">
          {files.map((f) => (
            <div key={f.name} className="file-row">
              <span
                style={{
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                }}
              >
                <span className={`status-dot status-${f.status}`} />
                {f.name}
              </span>
              <span style={{ color: "var(--muted)", flexShrink: 0 }}>
                {f.status === "indexed"
                  ? `${f.chunks ?? 0} chunks`
                  : f.status === "error"
                  ? "failed"
                  : f.status}
              </span>
            </div>
          ))}
        </div>
      )}

      <div className="mini-grid" style={{ marginTop: "0.9rem" }}>
        <div className="mini-stat">
          <div className="label">Documents</div>
          <div className="val">{stats.documents}</div>
        </div>
        <div className="mini-stat">
          <div className="label">Chunks</div>
          <div className="val">{stats.chunks}</div>
        </div>
        <div className="mini-stat">
          <div className="label">Dense Dim</div>
          <div className="val">{stats.dense_dim || 256}</div>
        </div>
        <div className="mini-stat">
          <div className="label">Index Status</div>
          <div
            className="val"
            style={{
              fontSize: "0.88rem",
              color: stats.chunks > 0 ? "var(--success)" : "var(--muted)",
            }}
          >
            {stats.chunks > 0 ? "Ready" : "Empty"}
          </div>
        </div>
      </div>
    </div>
  );
}