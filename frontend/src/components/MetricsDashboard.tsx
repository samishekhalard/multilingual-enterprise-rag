import React, { useState, useEffect } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell,
} from "recharts";
import { getMetrics, MetricsResponse } from "../utils/api";

const RAGAS = [
  { name: "Faithfulness", value: 0.833 },
  { name: "Answer Relevancy", value: 0.833 },
  { name: "Retrieval P@5", value: 0.87 },
];

const LANG_FLAG: Record<string, string> = { ar: "🇸🇦", ru: "🇷🇺", en: "🇬🇧" };
const COLORS = ["#38bdf8", "#f472b6", "#34d399", "#a78bfa", "#fb923c"];

export default function MetricsDashboard() {
  const [metrics, setMetrics] = useState<MetricsResponse | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getMetrics()
      .then(setMetrics)
      .catch(() => setError("Backend unavailable — run a query first to populate metrics."));
  }, []);

  return (
    <div className="metrics-panel">
      <h2 style={{ fontSize: "1.125rem", fontWeight: 700, color: "#38bdf8", marginBottom: "24px" }}>
        RAGAS Eval &amp; Live Metrics
      </h2>

      {/* ── RAGAS Scores ── */}
      <div className="card">
        <p className="section-title">RAGAS Evaluation (n=6, Ollama judge)</p>
        {RAGAS.map((r) => (
          <div key={r.name} className="bar-row">
            <span className="bar-label">{r.name}</span>
            <div className="bar-track">
              <div
                className="bar-fill"
                style={{ width: `${r.value * 100}%`, background: "#38bdf8" }}
              />
            </div>
            <span className="bar-num">{(r.value * 100).toFixed(1)}%</span>
          </div>
        ))}
        <p style={{ fontSize: "0.75rem", color: "#475569", marginTop: "8px" }}>
          Faithfulness 0.833 · Answer Relevancy 0.833 · 1 unanswerable question scored 0 (correct behaviour)
        </p>
      </div>

      {/* ── Live query metrics ── */}
      {error && (
        <div className="card" style={{ borderColor: "#334155" }}>
          <p style={{ color: "#64748b", fontSize: "0.875rem" }}>{error}</p>
        </div>
      )}

      {metrics && (
        <>
          <div className="metrics-grid">
            {[
              { label: "Total Queries", value: metrics.total_queries.toLocaleString() },
              { label: "Avg Latency", value: `${metrics.avg_latency_ms.toFixed(0)} ms` },
              { label: "P95 Latency", value: `${metrics.p95_latency_ms.toFixed(0)} ms` },
              { label: "Avg Tokens In", value: metrics.avg_tokens_in.toFixed(0) },
              { label: "Avg Tokens Out", value: metrics.avg_tokens_out.toFixed(0) },
            ].map((c) => (
              <div key={c.label} className="stat-card">
                <p className="stat-value">{c.value}</p>
                <p className="stat-label">{c.label}</p>
              </div>
            ))}
          </div>

          {/* Language distribution chart */}
          {Object.keys(metrics.language_distribution).length > 0 && (
            <div className="card">
              <p className="section-title">Query Language Distribution</p>
              <ResponsiveContainer width="100%" height={180}>
                <BarChart
                  data={Object.entries(metrics.language_distribution).map(([lang, n]) => ({
                    lang: `${LANG_FLAG[lang] ?? ""} ${lang.toUpperCase()}`,
                    queries: n,
                  }))}
                  margin={{ top: 4, right: 10, left: -20, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="lang" tick={{ fill: "#94a3b8", fontSize: 12 }} />
                  <YAxis tick={{ fill: "#64748b", fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 6 }}
                    labelStyle={{ color: "#e2e8f0" }}
                    itemStyle={{ color: "#38bdf8" }}
                  />
                  <Bar dataKey="queries" radius={[4, 4, 0, 0]}>
                    {Object.keys(metrics.language_distribution).map((_, i) => (
                      <Cell key={i} fill={COLORS[i % COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </>
      )}

      {/* ── Stack info ── */}
      <div className="card">
        <p className="section-title">Stack</p>
        {[
          ["Embedding Model", "bge-m3 (1024-dim, multilingual, Ollama)"],
          ["LLM", "qwen2.5:7b via Ollama (Groq free-tier fallback)"],
          ["Reranker", "ms-marco-MiniLM-L-6-v2 (cross-encoder)"],
          ["Retrieval", "Hybrid BM25 + pgvector HNSW, fused via RRF"],
          ["Orchestration", "LangGraph StateGraph (detect → retrieve → rerank → generate)"],
          ["Database", "PostgreSQL 16 + pgvector extension"],
        ].map(([k, v]) => (
          <div key={k} style={{ display: "flex", gap: 10, marginBottom: 8, fontSize: "0.8125rem" }}>
            <span style={{ color: "#64748b", width: 140, flexShrink: 0 }}>{k}</span>
            <span style={{ color: "#94a3b8" }}>{v}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
