from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class DocumentUploadResponse(BaseModel):
    document_id: int
    filename: str
    language: str
    total_chunks: int
    message: str


class ChunkResult(BaseModel):
    chunk_id: int
    document_id: int
    text: str
    language: str
    score: float
    rank: int


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    session_id: Optional[str] = None
    language_hint: Optional[str] = None


class QueryResponse(BaseModel):
    answer: str
    language: str
    sources: List[ChunkResult]
    latency_ms: float
    input_tokens: int
    output_tokens: int
    model_used: str
    session_id: Optional[str]


class HealthResponse(BaseModel):
    status: str
    version: str
    ollama_connected: bool
    db_connected: bool


class MetricsResponse(BaseModel):
    total_queries: int
    avg_latency_ms: float
    avg_tokens_in: float
    avg_tokens_out: float
    language_distribution: dict
    p95_latency_ms: float
