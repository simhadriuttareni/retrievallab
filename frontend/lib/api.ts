export type SearchMode = "dense" | "sparse" | "hybrid";

export interface QueryRequest {
  question: string;
  mode: SearchMode;
  rerank: boolean;
  doc_id?: string | null;
}

export interface Source {
  chunk_id: string;
  doc_id: string;
  page: number;
  text: string;
  score: number;
  dense_score?: number;
  sparse_score?: number;
  rerank_score?: number;
}

export interface PipelineTrace {
  candidate_count: number;
  returned_count: number;
  rerank_applied: boolean;
  mode: SearchMode;
  duration_ms: number;
}

export interface QueryResponse {
  answer: string;
  sources: Source[];
  citations: number[];
  latency_ms: number;
  tokens: number;
  cost_usd: number;
  trace?: PipelineTrace;
}

export interface IngestedFile {
  name: string;
  size: number;
  status: "queued" | "uploading" | "indexed" | "error";
  chunks?: number;
  message?: string;
}

export interface CorpusStats {
  documents: number;
  chunks: number;
  dense_dim: number;
  last_ingested: string | null;
}

export interface DocumentInfo {
  doc_id: string;
  filename: string;
  chunks: number;
  ingested_at: string | null;
}

export interface EvalRow {
  config: string;
  recall_at_k: number;
  recall_ci: [number, number];
  faithfulness: number | null;
  refusal_accuracy: number | null;
  p95_latency_ms: number | null;
}

export interface EvalReport {
  generated_at: string;
  k: number;
  n_questions: number;
  rows: EvalRow[];
}

const API_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "/api";

export async function askQuestion(req: QueryRequest): Promise<QueryResponse> {
  const res = await fetch(`${API_URL}/query`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`Query failed (${res.status}): ${detail}`);
  }
  return res.json();
}

export async function uploadDocuments(
  files: File[],
  onProgress?: (file: IngestedFile) => void
): Promise<IngestedFile[]> {
  const form = new FormData();
  files.forEach((f) => form.append("files", f));

  const optimistic: IngestedFile[] = files.map((f) => ({
    name: f.name,
    size: f.size,
    status: "uploading",
  }));
  optimistic.forEach((f) => onProgress?.(f));

  try {
    const res = await fetch(`${API_URL}/ingest`, {
      method: "POST",
      body: form,
    });
    if (!res.ok) {
      const detail = await res.text();
      throw new Error(detail || `Upload failed (${res.status})`);
    }
    const data = await res.json();
    const results: IngestedFile[] = (data.files ?? []).map((item: any) => ({
      name: item.name,
      size: item.size ?? 0,
      status: "indexed" as const,
      chunks: item.chunks ?? 0,
    }));
    results.forEach((f) => onProgress?.(f));
    return results;
  } catch (e) {
    const msg = e instanceof Error ? e.message : "Upload failed";
    const failed: IngestedFile[] = files.map((f) => ({
      name: f.name,
      size: f.size,
      status: "error" as const,
      message: msg,
    }));
    failed.forEach((f) => onProgress?.(f));
    return failed;
  }
}

export async function ingestSample(): Promise<IngestedFile[]> {
  const res = await fetch(`${API_URL}/ingest/sample`, { method: "POST" });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(detail || `Sample ingest failed (${res.status})`);
  }
  const data = await res.json();
  return (data.files ?? []).map((f: any) => ({
    name: f.name ?? "sample.txt",
    size: f.size ?? 0,
    status: "indexed" as const,
    chunks: f.chunks ?? 0,
  }));
}

export async function fetchStats(): Promise<CorpusStats> {
  const res = await fetch(`${API_URL}/stats`, { cache: "no-store" });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`Stats failed (${res.status}): ${detail}`);
  }
  return res.json();
}

export async function fetchDocuments(): Promise<DocumentInfo[]> {
  const res = await fetch(`${API_URL}/documents`, { cache: "no-store" });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`Documents failed (${res.status}): ${detail}`);
  }
  const data = await res.json();
  return data.documents ?? [];
}

export async function checkHealth(): Promise<boolean> {
  try {
    const res = await fetch(`${API_URL}/health`, { cache: "no-store" });
    return res.ok;
  } catch {
    return false;
  }
}