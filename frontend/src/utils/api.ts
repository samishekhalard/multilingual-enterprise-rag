import axios from "axios";

const BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export const api = axios.create({ baseURL: BASE });

export interface QueryRequest {
  query: string;
  top_k?: number;
  session_id?: string;
}

export interface ChunkResult {
  chunk_id: number;
  document_id: number;
  text: string;
  language: string;
  score: number;
  rank: number;
}

export interface QueryResponse {
  answer: string;
  language: string;
  sources: ChunkResult[];
  latency_ms: number;
  input_tokens: number;
  output_tokens: number;
  model_used: string;
  session_id: string;
}

export interface MetricsResponse {
  total_queries: number;
  avg_latency_ms: number;
  avg_tokens_in: number;
  avg_tokens_out: number;
  language_distribution: Record<string, number>;
  p95_latency_ms: number;
}

export async function sendQuery(req: QueryRequest): Promise<QueryResponse> {
  const { data } = await api.post<QueryResponse>("/api/v1/query", req);
  return data;
}

export async function uploadDocument(file: File): Promise<{ document_id: number; language: string; total_chunks: number }> {
  const form = new FormData();
  form.append("file", file);
  const { data } = await api.post("/api/v1/documents/upload", form);
  return data;
}

export async function listDocuments() {
  const { data } = await api.get("/api/v1/documents");
  return data;
}

export async function getMetrics(): Promise<MetricsResponse> {
  const { data } = await api.get<MetricsResponse>("/api/v1/metrics");
  return data;
}

export async function deleteDocument(documentId: number): Promise<void> {
  await api.delete(`/api/v1/documents/${documentId}`);
}

export async function getHealth() {
  const { data } = await api.get("/health");
  return data;
}
