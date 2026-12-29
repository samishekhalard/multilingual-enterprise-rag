-- PostgreSQL initialisation for multilingual-enterprise-rag
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    id          SERIAL PRIMARY KEY,
    filename    VARCHAR(512) NOT NULL,
    language    VARCHAR(10)  DEFAULT 'en',
    content_hash VARCHAR(64) UNIQUE NOT NULL,
    total_chunks INT          DEFAULT 0,
    created_at  TIMESTAMPTZ  DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS document_chunks (
    id           SERIAL PRIMARY KEY,
    document_id  INT   NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index  INT   NOT NULL,
    text         TEXT  NOT NULL,
    language     VARCHAR(10) DEFAULT 'en',
    embedding    VECTOR(1024),
    token_count  INT   DEFAULT 0,
    created_at   TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_chunks_doc_id ON document_chunks (document_id);
CREATE INDEX IF NOT EXISTS ix_chunks_embedding_hnsw
    ON document_chunks USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

CREATE TABLE IF NOT EXISTS query_logs (
    id               SERIAL PRIMARY KEY,
    query_text       TEXT        NOT NULL,
    language         VARCHAR(10) DEFAULT 'en',
    answer_text      TEXT,
    latency_ms       FLOAT,
    input_tokens     INT,
    output_tokens    INT,
    model_used       VARCHAR(128),
    retrieved_chunks INT,
    session_id       VARCHAR(64),
    created_at       TIMESTAMPTZ DEFAULT NOW()
);
