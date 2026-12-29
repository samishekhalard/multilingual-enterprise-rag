import React, { useState } from "react";
import ChatInterface from "./components/ChatInterface";
import DocumentUpload from "./components/DocumentUpload";
import MetricsDashboard from "./components/MetricsDashboard";

type Tab = "chat" | "docs" | "metrics";

export default function App() {
  const [tab, setTab] = useState<Tab>("chat");

  const tabs: { id: Tab; label: string }[] = [
    { id: "chat", label: "Chat" },
    { id: "docs", label: "Documents" },
    { id: "metrics", label: "Metrics" },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100vh" }}>
      <header style={{
        padding: "16px 24px",
        background: "#1e293b",
        borderBottom: "1px solid #334155",
        display: "flex",
        alignItems: "center",
        gap: "24px",
      }}>
        <h1 style={{ fontSize: "1.25rem", fontWeight: 700, color: "#38bdf8" }}>
          Multilingual RAG Assistant
        </h1>
        <span style={{ fontSize: "0.75rem", color: "#64748b" }}>
          Arabic · English · Russian
        </span>
        <nav style={{ marginLeft: "auto", display: "flex", gap: "4px" }}>
          {tabs.map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              style={{
                padding: "6px 16px",
                borderRadius: "6px",
                border: "none",
                cursor: "pointer",
                background: tab === t.id ? "#0ea5e9" : "#334155",
                color: tab === t.id ? "#fff" : "#94a3b8",
                fontWeight: tab === t.id ? 600 : 400,
                fontSize: "0.875rem",
              }}
            >
              {t.label}
            </button>
          ))}
        </nav>
      </header>

      <main style={{ flex: 1, overflow: "hidden" }}>
        {tab === "chat" && <ChatInterface />}
        {tab === "docs" && <DocumentUpload />}
        {tab === "metrics" && <MetricsDashboard />}
      </main>
    </div>
  );
}
