import React, { useState, useEffect, useRef, useCallback } from "react";
import { uploadDocument, listDocuments, deleteDocument } from "../utils/api";

interface Doc {
  id: number;
  filename: string;
  language: string;
  total_chunks: number;
  created_at: string;
}

const LANG_LABEL: Record<string, string> = { en: "EN", ru: "RU", ar: "AR" };

function LangBadge({ lang }: { lang: string }) {
  const cls = ["en", "ru", "ar"].includes(lang) ? `lang-${lang}` : "lang-other";
  return <span className={`lang-badge ${cls}`}>{LANG_LABEL[lang] ?? lang.toUpperCase()}</span>;
}

function StatusPill({ chunks }: { chunks: number }) {
  if (chunks > 0) return <span className="status-pill status-ready">● Ready</span>;
  return <span className="status-pill status-processing">◌ Indexing…</span>;
}

export default function DocumentSidebar() {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [uploading, setUploading] = useState(false);
  const [flash, setFlash] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const fetchDocs = useCallback(async () => {
    try {
      const data = await listDocuments();
      setDocs(data.documents ?? []);
    } catch {
      /* ignore — backend may still be starting */
    }
  }, []);

  /* Poll while any doc is still processing */
  useEffect(() => {
    fetchDocs();
  }, [fetchDocs]);

  useEffect(() => {
    const hasProcessing = docs.some((d) => d.total_chunks === 0);
    if (hasProcessing) {
      if (!pollRef.current) {
        pollRef.current = setInterval(fetchDocs, 2500);
      }
    } else {
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    }
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, [docs, fetchDocs]);

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setFlash("");
    try {
      await uploadDocument(file);
      setFlash(`"${file.name}" accepted for indexing`);
      await fetchDocs();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setFlash(msg === "Document already ingested" ? "Already in library." : "Upload failed — check backend.");
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  async function handleDelete(id: number, name: string) {
    if (!confirm(`Delete "${name}"?`)) return;
    try {
      await deleteDocument(id);
      setFlash(`"${name}" deleted.`);
      await fetchDocs();
    } catch {
      setFlash("Delete failed.");
    }
  }

  return (
    <aside className="sidebar">
      <div className="sidebar-header">Document Library · {docs.length}</div>

      <div className="sidebar-scroll">
        {docs.length === 0 && (
          <p style={{ fontSize: "0.75rem", color: "#475569", textAlign: "center", marginTop: "20px" }}>
            No documents yet.<br />Upload one to begin.
          </p>
        )}
        {docs.map((doc) => (
          <div key={doc.id} className="doc-card">
            <div style={{ fontSize: "1rem", lineHeight: 1 }}>📄</div>
            <div className="doc-card-body">
              <div className="doc-name" title={doc.filename}>{doc.filename}</div>
              <div className="doc-meta">
                <LangBadge lang={doc.language} />
                <StatusPill chunks={doc.total_chunks} />
                {doc.total_chunks > 0 && (
                  <span className="chunk-count">{doc.total_chunks} chunks</span>
                )}
              </div>
            </div>
            <button
              className="btn-ghost"
              onClick={() => handleDelete(doc.id, doc.filename)}
              title="Delete"
            >
              🗑
            </button>
          </div>
        ))}
      </div>

      <div className="sidebar-footer">
        {flash && (
          <p style={{ fontSize: "0.75rem", color: "#22d3ee", marginBottom: "8px" }}>{flash}</p>
        )}
        <label>
          <button
            className="btn-primary"
            disabled={uploading}
            onClick={() => fileRef.current?.click()}
            type="button"
          >
            {uploading ? "Uploading…" : "+ Upload Document"}
          </button>
          <input
            ref={fileRef}
            type="file"
            accept=".txt,.pdf,.docx"
            onChange={handleUpload}
            disabled={uploading}
            style={{ display: "none" }}
          />
        </label>
        <p style={{ fontSize: "0.6875rem", color: "#475569", marginTop: "6px", textAlign: "center" }}>
          .txt · .pdf · .docx · max 50 MB
        </p>
      </div>
    </aside>
  );
}
