import React, { useState, useEffect, useRef } from "react";
import { uploadDocument, listDocuments } from "../utils/api";

interface Doc {
  id: number;
  filename: string;
  language: string;
  total_chunks: number;
  created_at: string;
}

export default function DocumentUpload() {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => { fetchDocs(); }, []);

  async function fetchDocs() {
    try {
      const data = await listDocuments();
      setDocs(data.documents ?? []);
    } catch {}
  }

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setMessage("");
    try {
      const res = await uploadDocument(file);
      setMessage(`Uploaded: ${file.name} (lang: ${res.language}, chunks: ${res.total_chunks || "processing…"})`);
      await fetchDocs();
    } catch {
      setMessage("Upload failed. Check backend connection.");
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  const langFlag: Record<string, string> = { ar: "🇸🇦", ru: "🇷🇺", en: "🇬🇧" };

  return (
    <div style={{ padding: "24px", maxWidth: "800px", margin: "0 auto" }}>
      <h2 style={{ marginBottom: "20px", color: "#38bdf8" }}>Document Library</h2>

      <label style={{
        display: "inline-block",
        padding: "10px 24px",
        background: uploading ? "#334155" : "#0ea5e9",
        borderRadius: "8px",
        cursor: uploading ? "default" : "pointer",
        fontWeight: 600,
        marginBottom: "16px",
      }}>
        {uploading ? "Uploading…" : "Upload Document"}
        <input
          ref={fileRef}
          type="file"
          accept=".txt,.pdf,.docx"
          onChange={handleUpload}
          disabled={uploading}
          style={{ display: "none" }}
        />
      </label>

      {message && (
        <p style={{ marginBottom: "16px", color: "#22d3ee", fontSize: "0.875rem" }}>{message}</p>
      )}

      <p style={{ marginBottom: "12px", color: "#64748b", fontSize: "0.875rem" }}>
        Supports .txt, .pdf, .docx — auto-detects Arabic, English, Russian
      </p>

      {docs.length === 0 ? (
        <p style={{ color: "#475569", fontStyle: "italic" }}>No documents yet.</p>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
          {docs.map((doc) => (
            <div key={doc.id} style={{
              padding: "14px 18px",
              background: "#1e293b",
              border: "1px solid #334155",
              borderRadius: "10px",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
            }}>
              <div>
                <p style={{ fontWeight: 600, marginBottom: "2px" }}>{doc.filename}</p>
                <p style={{ fontSize: "0.75rem", color: "#64748b" }}>
                  {langFlag[doc.language] ?? ""} {doc.language?.toUpperCase()} · {doc.total_chunks} chunks
                </p>
              </div>
              <span style={{ fontSize: "0.75rem", color: "#475569" }}>
                {new Date(doc.created_at).toLocaleDateString()}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
