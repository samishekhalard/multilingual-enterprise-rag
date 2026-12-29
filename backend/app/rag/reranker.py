from typing import Any, Dict, List

from app.core.config import get_settings
from app.core.logging_config import logger

settings = get_settings()

_reranker = None


def get_reranker():
    global _reranker
    if _reranker is None:
        from sentence_transformers import CrossEncoder  # lazy — avoids torch at import time

        logger.info("Loading reranker: %s", settings.reranker_model)
        _reranker = CrossEncoder(settings.reranker_model)
    return _reranker


def rerank(
    query: str,
    chunks: List[Dict[str, Any]],
    top_k: int = None,
) -> List[Dict[str, Any]]:
    if not chunks:
        return []

    top_k = top_k or settings.top_k_rerank
    reranker = get_reranker()

    pairs = [(query, c["text"]) for c in chunks]
    scores = reranker.predict(pairs)

    ranked = sorted(
        zip(chunks, scores),
        key=lambda x: x[1],
        reverse=True,
    )

    results = []
    for rank, (chunk, score) in enumerate(ranked[:top_k]):
        results.append({**chunk, "score": float(score), "rank": rank + 1})

    logger.info("rerank | input=%d output=%d", len(chunks), len(results))
    return results
