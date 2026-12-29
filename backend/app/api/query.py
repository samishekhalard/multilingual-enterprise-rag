import uuid
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.core.database import get_db
from app.core.logging_config import log_query_event, logger
from app.models.schemas import QueryRequest, QueryResponse, ChunkResult, MetricsResponse
from app.rag.graph import get_rag_app

router = APIRouter()


@router.post("/query", response_model=QueryResponse)
async def query_documents(
    req: QueryRequest,
    db: AsyncSession = Depends(get_db),
):
    session_id = req.session_id or str(uuid.uuid4())
    rag_app = get_rag_app()

    initial_state = {
        "query": req.query,
        "language": req.language_hint or "",
        "context_chunks": [],
        "answer": "",
        "input_tokens": 0,
        "output_tokens": 0,
        "model_used": "",
        "latency_ms": 0.0,
        "db": db,
        "top_k": req.top_k,
        "session_id": session_id,
    }

    final_state = await rag_app.ainvoke(initial_state)

    log_query_event(
        query=req.query,
        language=final_state["language"],
        retrieved_count=len(final_state["context_chunks"]),
        latency_ms=final_state["latency_ms"],
        input_tokens=final_state["input_tokens"],
        output_tokens=final_state["output_tokens"],
        model=final_state["model_used"],
        session_id=session_id,
    )

    await db.execute(
        text(
            """
            INSERT INTO query_logs
              (query_text, language, answer_text, latency_ms, input_tokens,
               output_tokens, model_used, retrieved_chunks, session_id)
            VALUES (:q, :lang, :ans, :lat, :inp, :out, :mod, :ret, :sid)
            """
        ),
        {
            "q": req.query,
            "lang": final_state["language"],
            "ans": final_state["answer"],
            "lat": final_state["latency_ms"],
            "inp": final_state["input_tokens"],
            "out": final_state["output_tokens"],
            "mod": final_state["model_used"],
            "ret": len(final_state["context_chunks"]),
            "sid": session_id,
        },
    )
    await db.commit()

    sources = [
        ChunkResult(
            chunk_id=c["chunk_id"],
            document_id=c["document_id"],
            text=c["text"][:500],
            language=c["language"],
            score=c["score"],
            rank=c.get("rank", i + 1),
        )
        for i, c in enumerate(final_state["context_chunks"])
    ]

    return QueryResponse(
        answer=final_state["answer"],
        language=final_state["language"],
        sources=sources,
        latency_ms=final_state["latency_ms"],
        input_tokens=final_state["input_tokens"],
        output_tokens=final_state["output_tokens"],
        model_used=final_state["model_used"],
        session_id=session_id,
    )


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text(
            """
            SELECT
              COUNT(*) AS total,
              AVG(latency_ms) AS avg_lat,
              AVG(input_tokens) AS avg_in,
              AVG(output_tokens) AS avg_out,
              PERCENTILE_CONT(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95_lat
            FROM query_logs
            """
        )
    )
    row = result.fetchone()

    lang_result = await db.execute(
        text(
            "SELECT language, COUNT(*) AS n FROM query_logs GROUP BY language"
        )
    )
    lang_dist = {r.language: r.n for r in lang_result}

    return MetricsResponse(
        total_queries=row.total or 0,
        avg_latency_ms=float(row.avg_lat or 0),
        avg_tokens_in=float(row.avg_in or 0),
        avg_tokens_out=float(row.avg_out or 0),
        language_distribution=lang_dist,
        p95_latency_ms=float(row.p95_lat or 0),
    )
