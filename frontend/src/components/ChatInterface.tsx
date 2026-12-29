import React, { useState, useRef, useEffect } from "react";
import { sendQuery, QueryResponse } from "../utils/api";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  language?: string;
  latency_ms?: number;
  sources?: QueryResponse["sources"];
  model_used?: string;
}

export default function ChatInterface() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionId] = useState(() => crypto.randomUUID());
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const query = input.trim();
    if (!query || loading) return;

    const userMsg: Message = { id: crypto.randomUUID(), role: "user", content: query };
    setMessages((m) => [...m, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const res = await sendQuery({ query, session_id: sessionId, top_k: 5 });
      const assistantMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: res.answer,
        language: res.language,
        latency_ms: res.latency_ms,
        sources: res.sources,
        model_used: res.model_used,
      };
      setMessages((m) => [...m, assistantMsg]);
    } catch {
      setMessages((m) => [
        ...m,
        { id: crypto.randomUUID(), role: "assistant", content: "Error connecting to backend. Is the server running?" },
      ]);
    } finally {
      setLoading(false);
    }
  }

  const langFlag: Record<string, string> = { ar: "🇸🇦", ru: "🇷🇺", en: "🇬🇧" };

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%", padding: "16px 24px" }}>
      <div style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: "12px", paddingBottom: "8px" }}>
        {messages.length === 0 && (
          <div style={{ textAlign: "center", color: "#475569", marginTop: "80px" }}>
            <p style={{ fontSize: "1.5rem", marginBottom: "8px" }}>Ask anything in Arabic, English, or Russian</p>
            <p style={{ fontSize: "0.875rem" }}>Upload documents first, then query them in any language.</p>
          </div>
        )}
        {messages.map((msg) => (
          <div key={msg.id} style={{
            alignSelf: msg.role === "user" ? "flex-end" : "flex-start",
            maxWidth: "75%",
          }}>
            <div style={{
              padding: "12px 16px",
              borderRadius: msg.role === "user" ? "16px 16px 4px 16px" : "16px 16px 16px 4px",
              background: msg.role === "user" ? "#0ea5e9" : "#1e293b",
              border: msg.role === "assistant" ? "1px solid #334155" : "none",
              direction: msg.language === "ar" ? "rtl" : "ltr",
            }}>
              <p style={{ fontSize: "0.9375rem", lineHeight: 1.6 }}>{msg.content}</p>
            </div>
            {msg.role === "assistant" && msg.latency_ms && (
              <div style={{ fontSize: "0.75rem", color: "#475569", marginTop: "4px", display: "flex", gap: "12px" }}>
                <span>{langFlag[msg.language ?? "en"] ?? ""} {msg.language?.toUpperCase()}</span>
                <span>{msg.latency_ms.toFixed(0)}ms</span>
                <span>{msg.model_used}</span>
                {msg.sources && <span>{msg.sources.length} sources</span>}
              </div>
            )}
            {msg.role === "assistant" && msg.sources && msg.sources.length > 0 && (
              <details style={{ marginTop: "6px" }}>
                <summary style={{ fontSize: "0.75rem", color: "#64748b", cursor: "pointer" }}>
                  View sources ({msg.sources.length})
                </summary>
                <div style={{ marginTop: "6px", display: "flex", flexDirection: "column", gap: "6px" }}>
                  {msg.sources.map((s) => (
                    <div key={s.chunk_id} style={{
                      padding: "8px 12px",
                      background: "#0f172a",
                      border: "1px solid #1e293b",
                      borderRadius: "6px",
                      fontSize: "0.8125rem",
                      color: "#94a3b8",
                    }}>
                      <span style={{ color: "#38bdf8", fontWeight: 600 }}>#{s.rank}</span> {s.text.slice(0, 200)}…
                    </div>
                  ))}
                </div>
              </details>
            )}
          </div>
        ))}
        {loading && (
          <div style={{ alignSelf: "flex-start", color: "#64748b", fontStyle: "italic", fontSize: "0.875rem" }}>
            Retrieving and generating…
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form onSubmit={handleSubmit} style={{ display: "flex", gap: "8px", paddingTop: "12px", borderTop: "1px solid #1e293b" }}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask in Arabic, English, or Russian…"
          disabled={loading}
          style={{
            flex: 1,
            padding: "10px 16px",
            borderRadius: "8px",
            border: "1px solid #334155",
            background: "#1e293b",
            color: "#e2e8f0",
            fontSize: "0.9375rem",
            outline: "none",
          }}
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          style={{
            padding: "10px 20px",
            borderRadius: "8px",
            border: "none",
            background: loading ? "#334155" : "#0ea5e9",
            color: "#fff",
            fontWeight: 600,
            cursor: loading ? "default" : "pointer",
          }}
        >
          Send
        </button>
      </form>
    </div>
  );
}
