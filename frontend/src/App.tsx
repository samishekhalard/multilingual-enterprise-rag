import React, { useState } from "react";
import DocumentSidebar from "./components/DocumentSidebar";
import ChatPanel from "./components/ChatPanel";
import MetricsDashboard from "./components/MetricsDashboard";

type View = "chat" | "metrics";

export default function App() {
  const [view, setView] = useState<View>("chat");

  return (
    <div className="app-root">
      {/* ── Header ── */}
      <header className="app-header">
        <div className="header-brand">
          <span className="header-title">Multilingual RAG</span>
          <span className="header-sub">Arabic · English · Russian</span>
        </div>
        <nav className="header-nav">
          <button
            className={`nav-btn ${view === "chat" ? "active" : ""}`}
            onClick={() => setView("chat")}
          >
            Chat
          </button>
          <button
            className={`nav-btn ${view === "metrics" ? "active" : ""}`}
            onClick={() => setView("metrics")}
          >
            Metrics
          </button>
        </nav>
      </header>

      {/* ── Body ── */}
      <div className="app-body">
        <DocumentSidebar />
        <main className="app-main">
          {view === "chat" ? <ChatPanel /> : <MetricsDashboard />}
        </main>
      </div>
    </div>
  );
}
