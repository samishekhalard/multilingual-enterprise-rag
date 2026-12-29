import React, { useState, useRef, useEffect, useCallback } from "react";
import { sendQuery, QueryResponse } from "../utils/api";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  language?: string;
  latency_ms?: number;
  sources?: QueryResponse["sources"];
  model_used?: string;
  input_tokens?: number;
  output_tokens?: number;
}

const STARTERS = [
  "What is retrieval-augmented generation and how does it work?",
  "ما هي تقنية RAG وكيف تعمل؟",
  "Что такое векторная база данных и зачем она нужна?",
  "Summarize the key points from the uploaded documents",
];

const LANG_FLAG: Record<string, string> = { ar: "🇸🇦", ru: "🇷🇺", en: "🇬🇧" };

/** Render answer text, turning [1] [2] etc. into inline citation superscripts */
function AnswerText({
  text,
  onCiteClick,
}: {
  text: string;
  onCiteClick: (n: number) => void;
}) {
  const parts = text.split(/(\[\d+\])/g);
  return (
    <>
      {parts.map((part, i) => {
        const match = part.match(/^\[(\d+)\]$/);
        if (match) {
          const n = parseInt(match[1], 10);
          return (
            <span
              key={i}
              className="citation"
              onClick={() => onCiteClick(n)}
              title={`Source ${n}`}
            >
              {n}
            </span>
          );
        }
        return <span key={i}>{part}</span>;
      })}
    </>
  );
}

function ScoreClass(score: number) {
  if (score >= 0.6) return "score-high";
  if (score >= 0.3) return "score-mid";
  return "score-low";
}

function SourcesSection({
  sources,
  highlighted,
}: {
  sources: QueryResponse["sources"];
  highlighted: number | null;
}) {
  const [open, setOpen] = useState(false);

  if (!sources || sources.length === 0) return null;

  return (
    <>
      <div className="sources-toggle" onClick={() => setOpen((o) => !o)}>
        <span>{open ? "▾" : "▸"}</span>
        <span>Retrieved Context ({sources.length} chunks)</span>
      </div>
      {open && (
        <div className="sources-list">
          {sources.map((s) => (
            <div
              key={s.chunk_id}
              className={`source-card ${highlighted === s.rank ? "highlighted" : ""}`}
            >
              <div className="source-header">
                <span className="source-rank">#{s.rank}</span>
                <span className={`source-score ${ScoreClass(s.score)}`}>
                  {s.score.toFixed(3)}
                </span>
                <span
                  className={`lang-badge lang-${
                    ["en", "ru", "ar"].includes(s.language) ? s.language : "other"
                  }`}
                >
                  {s.language.toUpperCase()}
                </span>
                <span style={{ fontSize: "0.6875rem", color: "#475569", marginLeft: "auto" }}>
                  doc {s.document_id}
                </span>
              </div>
              <div className="source-text">{s.text.slice(0, 280)}{s.text.length > 280 ? "…" : ""}</div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}

export default function ChatPanel() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sessionId] = useState(() => crypto.randomUUID());
  const [highlighted, setHighlighted] = useState<number | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const submit = useCallback(
    async (query: string) => {
      if (!query.trim() || loading) return;
      const userMsg: Message = { id: crypto.randomUUID(), role: "user", content: query };
      setMessages((m) => [...m, userMsg]);
      setInput("");
      setLoading(true);

      try {
        const res = await sendQuery({ query, session_id: sessionId, top_k: 5 });
        setMessages((m) => [
          ...m,
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content: res.answer,
            language: res.language,
            latency_ms: res.latency_ms,
            sources: res.sources,
            model_used: res.model_used,
            input_tokens: res.input_tokens,
            output_tokens: res.output_tokens,
          },
        ]);
      } catch {
        setMessages((m) => [
          ...m,
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content:
              "⚠️ Could not reach the backend. Make sure the server is running on port 8000.",
          },
        ]);
      } finally {
        setLoading(false);
      }
    },
    [loading, sessionId]
  );

  function handleKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit(input);
    }
  }

  return (
    <div className="chat-panel">
      {/* ── Messages ── */}
      <div className="chat-messages">
        {messages.length === 0 && !loading && (
          <div className="chat-empty">
            <p className="chat-empty-title">Ask anything about your documents</p>
            <div className="starter-chips">
              {STARTERS.map((s) => (
                <button key={s} className="chip" onClick={() => submit(s)}>
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <div key={msg.id} className={`message-row ${msg.role}`}>
            <div className="bubble-wrapper">
              <div
                className={`bubble ${
                  msg.role === "user" ? "bubble-user" : "bubble-assistant"
                } ${msg.language === "ar" ? "bubble-rtl" : ""}`}
              >
                {msg.role === "assistant" ? (
                  <AnswerText
                    text={msg.content}
                    onCiteClick={(n) => setHighlighted(n === highlighted ? null : n)}
                  />
                ) : (
                  msg.content
                )}
              </div>

              {/* Telemetry */}
              {msg.role === "assistant" && msg.latency_ms !== undefined && (
                <div className="telemetry">
                  {msg.language && (
                    <span className="telemetry-pill">
                      {LANG_FLAG[msg.language] ?? ""} {msg.language.toUpperCase()}
                    </span>
                  )}
                  <span className="telemetry-pill">
                    ⚡ {msg.latency_ms.toFixed(0)} ms
                  </span>
                  {msg.model_used && (
                    <span className="telemetry-pill">🤖 {msg.model_used}</span>
                  )}
                  {msg.sources && (
                    <span className="telemetry-pill">📚 {msg.sources.length} sources</span>
                  )}
                  {msg.input_tokens !== undefined && (
                    <span className="telemetry-pill">
                      🔤 {msg.input_tokens}↑ {msg.output_tokens}↓
                    </span>
                  )}
                </div>
              )}

              {/* Sources */}
              {msg.role === "assistant" && (
                <SourcesSection sources={msg.sources ?? []} highlighted={highlighted} />
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="message-row assistant">
            <div className="bubble bubble-assistant thinking">
              <div className="dot" />
              <div className="dot" />
              <div className="dot" />
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* ── Input ── */}
      <div className="chat-input-row">
        <textarea
          ref={textareaRef}
          className="chat-input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask in Arabic, English, or Russian… (Enter to send, Shift+Enter for newline)"
          disabled={loading}
          rows={1}
        />
        <button
          className="send-btn"
          onClick={() => submit(input)}
          disabled={loading || !input.trim()}
        >
          Send →
        </button>
      </div>
    </div>
  );
}
