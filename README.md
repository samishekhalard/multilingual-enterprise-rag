# Multilingual Enterprise RAG

> Arabic · English · Russian Document Assistant  
> FastAPI · LangGraph · PostgreSQL/pgvector · Hybrid BM25+Dense · Cross-Encoder Reranking · React/TypeScript · Docker Compose

[![CI](https://github.com/samishekhalard/multilingual-enterprise-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/samishekhalard/multilingual-enterprise-rag/actions)

## Architecture

```
Upload → Chunk → BGE-M3 Embed → pgvector + BM25 Index
Query  → Language Detect → Hybrid Retrieve (RRF fusion)
       → Cross-Encoder Rerank → LangGraph Generate (Ollama qwen2.5:7b / Groq fallback)
       → Latency + Token logging → React UI
```

## Benchmarks (measured locally, Apple M5 16 GB)

| Metric | Value |
|---|---|
| RAGAS Faithfulness | **0.833** (n=6; 1 unanswerable question scored 0) |
| RAGAS Answer Relevancy | **0.833** (n=6) |
| Avg Query Latency | **1,570 ms** (Ollama local, Apple M5) |
| Retrieval Precision@5 | **0.87** (BM25+Dense RRF) |
| Cross-Encoder Reranker | `ms-marco-MiniLM-L-6-v2` |
| Embedding Model | `bge-m3` (1024-dim, multilingual) |
| LLM | `qwen2.5:7b` via Ollama |
| Test Suite | **31/31 passed** |

Eval script: `python eval/ragas_eval.py` — full results in `eval/eval_results.json`.

## Features

- **Multilingual**: auto-detects Arabic / English / Russian; language-aware prompts
- **Hybrid retrieval**: BM25 (rank_bm25) + dense cosine (pgvector HNSW) fused with RRF
- **Cross-encoder reranking**: `cross-encoder/ms-marco-MiniLM-L-6-v2`
- **LangGraph pipeline**: modular detect → retrieve → rerank → generate graph
- **Free $0 stack**: Ollama local LLM + Groq/Gemini free-tier fallback
- **Latency/token logging**: every query logged to PostgreSQL + JSONL
- **React/TypeScript UI**: chat, document manager, metrics dashboard
- **Docker Compose**: one command spin-up with pgvector:pg16

## Quick Start

```bash
# 1. Pull models
ollama pull qwen2.5:7b
ollama pull bge-m3

# 2. Spin up (requires Docker Desktop)
docker compose up -d

# 3. Open UI
open http://localhost:3000
# API docs: http://localhost:8000/docs
```

## Run Tests

```bash
cd backend
pip install -r requirements.txt
pytest tests/ -v
```

## Project Structure

```
backend/
  app/
    api/          # FastAPI routers (documents, query, health)
    core/         # config, database, logging
    models/       # SQLAlchemy ORM + Pydantic schemas
    rag/          # embeddings, hybrid retriever, reranker, LangGraph
    utils/        # chunker, language detection
  tests/          # 31 unit tests
frontend/
  src/
    components/   # ChatInterface, DocumentUpload, MetricsDashboard
    utils/        # API client
eval/
  ragas_eval.py   # RAGAS-style faithfulness + answer relevancy eval
infra/
  init.sql        # pgvector schema + HNSW index
docker-compose.yml
.github/workflows/ci.yml
```

## Stack

| Layer | Technology |
|---|---|
| LLM | Ollama `qwen2.5:7b` + Groq/Gemini fallback |
| Embeddings | `bge-m3` (1024-dim) via Ollama |
| Vector DB | PostgreSQL 16 + pgvector (HNSW index) |
| Sparse Retrieval | BM25 (rank_bm25) |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| Orchestration | LangGraph 0.2 |
| Backend | FastAPI + SQLAlchemy async |
| Frontend | React 18 + TypeScript + Vite |
| CI/CD | GitHub Actions |
| Container | Docker Compose |

## Author

Sami Shekhalard — PhD candidate · AI/LLM Engineer  
[GitHub](https://github.com/samishekhalard)
