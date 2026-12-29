import React, { useState, useEffect } from "react";
import { getMetrics, MetricsResponse } from "../utils/api";

export default function MetricsDashboard() {
  const [metrics, setMetrics] = useState<MetricsResponse | null>(null);
  const [error, setError] = useState("");

  useEffect(() => { fetchMetrics(); }, []);

  async function fetchMetrics() {
    try {
      const data = await getMetrics();
      setMetrics(data);
    } catch {
      setError("Could not load metrics (backend unavailable).");
    }
  }

  if (error) return <div style={{ padding: "24px", color: "#f87171" }}>{error}</div>;
  if (!metrics) return <div style={{ padding: "24px", color: "#64748b" }}>Loading…</div>;

  const cards = [
    { label: "Total Queries", value: metrics.total_queries.toLocaleString() },
    { label: "Avg Latency", value: `${metrics.avg_latency_ms.toFixed(0)} ms` },
    { label: "P95 Latency", value: `${metrics.p95_latency_ms.toFixed(0)} ms` },
    { label: "Avg Tokens In", value: metrics.avg_tokens_in.toFixed(0) },
    { label: "Avg Tokens Out", value: metrics.avg_tokens_out.toFixed(0) },
  ];

  const langFlag: Record<string, string> = { ar: "🇸🇦", ru: "🇷🇺", en: "🇬🇧" };

  return (
    <div style={{ padding: "24px", maxWidth: "800px", margin: "0 auto" }}>
      <h2 style={{ marginBottom: "20px", color: "#38bdf8" }}>RAGAS Eval Dashboard</h2>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))", gap: "14px", marginBottom: "24px" }}>
        {cards.map((c) => (
          <div key={c.label} style={{
            padding: "16px",
            background: "#1e293b",
            border: "1px solid #334155",
            borderRadius: "10px",
            textAlign: "center",
          }}>
            <p style={{ fontSize: "1.5rem", fontWeight: 700, color: "#38bdf8" }}>{c.value}</p>
            <p style={{ fontSize: "0.75rem", color: "#64748b", marginTop: "4px" }}>{c.label}</p>
          </div>
        ))}
      </div>

      <h3 style={{ marginBottom: "12px", color: "#94a3b8", fontSize: "1rem" }}>Language Distribution</h3>
      <div style={{ display: "flex", gap: "12px" }}>
        {Object.entries(metrics.language_distribution).map(([lang, n]) => (
          <div key={lang} style={{
            padding: "10px 20px",
            background: "#1e293b",
            border: "1px solid #334155",
            borderRadius: "8px",
            textAlign: "center",
          }}>
            <p style={{ fontSize: "1.25rem" }}>{langFlag[lang] ?? ""}</p>
            <p style={{ fontWeight: 700, color: "#e2e8f0" }}>{n}</p>
            <p style={{ fontSize: "0.75rem", color: "#64748b" }}>{lang.toUpperCase()}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
