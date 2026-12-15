"use client";

import { useCallback, useEffect, useState } from "react";
import UploadPanel from "@/components/UploadPanel";
import QueryForm from "@/components/QueryForm";
import AnswerView from "@/components/AnswerView";
import SourceList from "@/components/SourceList";
import RunStats from "@/components/RunStats";
import {
  askQuestion,
  fetchStats,
  fetchDocuments,
  type QueryResponse,
  type SearchMode,
  type CorpusStats,
  type IngestedFile,
  type DocumentInfo,
} from "@/lib/api";

interface Turn {
  id: number;
  question: string;
  mode: SearchMode;
  rerank: boolean;
  docId: string | null;
  response: QueryResponse;
}

export default function AskPage() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [activeCitation, setActiveCitation] = useState<number | null>(null);
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [stats, setStats] = useState<CorpusStats>({
    documents: 0,
    chunks: 0,
    dense_dim: 256,
    last_ingested: null,
  });

  const refreshCorpus = useCallback(async () => {
    try {
      const [s, docs] = await Promise.all([fetchStats(), fetchDocuments()]);
      setStats(s);
      setDocuments(docs);
    } catch {
      // Backend unreachable; keep current state
    }
  }, []);

  useEffect(() => {
    refreshCorpus();
  }, [refreshCorpus]);

  function handleUploaded(_files: IngestedFile[]) {
    refreshCorpus();
    setTimeout(refreshCorpus, 400);
  }

  async function handleAsk(
    question: string,
    mode: SearchMode,
    rerank: boolean,
    docId: string | null
  ) {
    setLoading(true);
    setError(null);
    setActiveCitation(null);
    try {
      const res = await askQuestion({ question, mode, rerank, doc_id: docId });
      setTurns((prev) => [
        { id: Date.now(), question, mode, rerank, docId, response: res },
        ...prev,
      ]);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  }

  const latest = turns[0];

  return (
    <div className="page">
      <div className="hero">
        <div>
          <h1>Grounded RAG Workspace</h1>
          <p>
            Ingest documents, switch between dense, sparse, and hybrid retrieval,
            apply cross-encoder reranking, and audit every citation.
          </p>
        </div>
        <span className="badge success">Evaluation-First RAG</span>
      </div>

      <div className="workspace">
        <aside className="sidebar">
          <UploadPanel
            stats={stats}
            onUploaded={handleUploaded}
            onRefresh={refreshCorpus}
          />
        </aside>

        <section className="main-panel">
          <QueryForm
            onAsk={handleAsk}
            loading={loading}
            documents={documents}
          />

          {error && (
            <div className="alert error">
              <strong>Request failed:</strong> {error}
            </div>
          )}

          {loading && (
            <div className="card">
              <div
                className="skeleton"
                style={{ height: 18, width: "35%", marginBottom: 12 }}
              />
              <div
                className="skeleton"
                style={{ height: 14, width: "92%", marginBottom: 8 }}
              />
              <div className="skeleton" style={{ height: 14, width: "78%" }} />
            </div>
          )}

          {!loading && latest && (
            <>
              <div className="card">
                <div className="card-header">
                  <h2 className="card-title">Pipeline Trace</h2>
                  <span className="badge">
                    {latest.mode} {latest.rerank ? "+ rerank" : ""}
                    {latest.docId ? ` · ${latest.docId}` : " · all docs"}
                  </span>
                </div>
                <div className="pipeline">
                  <span className="step-pill">1. Chunk</span>
                  <span className="step-arrow">→</span>
                  <span className="step-pill">2. Embed ({latest.mode})</span>
                  <span className="step-arrow">→</span>
                  <span className="step-pill">
                    3. Retrieve {latest.response.sources.length} chunks
                  </span>
                  {latest.rerank && (
                    <>
                      <span className="step-arrow">→</span>
                      <span className="step-pill">4. Rerank</span>
                    </>
                  )}
                  <span className="step-arrow">→</span>
                  <span className="step-pill">5. Grounded Answer</span>
                </div>
              </div>

              <AnswerView
                answer={latest.response.answer}
                citations={latest.response.citations}
                activeCitation={activeCitation}
                onCitationClick={setActiveCitation}
              />

              <RunStats
                latencyMs={latest.response.latency_ms}
                tokens={latest.response.tokens}
                costUsd={latest.response.cost_usd}
                sourceCount={latest.response.sources.length}
              />

              <SourceList
                sources={latest.response.sources}
                activeIndex={activeCitation}
              />
            </>
          )}

          {turns.length > 1 && (
            <div className="card">
              <div className="card-header">
                <h2 className="card-title">Recent Queries ({turns.length - 1})</h2>
              </div>
              {turns.slice(1).map((t) => (
                <div key={t.id} className="chat-turn">
                  <div className="chat-q">{t.question}</div>
                  <div style={{ fontSize: "0.88rem", color: "var(--fg-secondary)" }}>
                    {t.response.answer.slice(0, 180)}
                    {t.response.answer.length > 180 ? "…" : ""}
                  </div>
                  <div className="chat-meta">
                    <span>mode: {t.mode}</span>
                    <span>rerank: {t.rerank ? "on" : "off"}</span>
                    <span>scope: {t.docId ?? "all"}</span>
                    <span>{t.response.latency_ms.toFixed(0)} ms</span>
                    <span>{t.response.sources.length} sources</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}