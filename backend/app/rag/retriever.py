from typing import Any, Dict, List, Tuple

import numpy as np
from rank_bm25 import BM25Okapi
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging_config import logger
from app.rag.embeddings import embed_query

settings = get_settings()


def tokenize(text: str) -> List[str]:
    import re
    text = text.lower()
    tokens = re.findall(r"\b[\w؀-ۿЀ-ӿ]+\b", text)
    return tokens if tokens else text.split()


class HybridRetriever:
    def __init__(self, chunks: List[Dict[str, Any]]):
        self.chunks = chunks
        self._corpus = [tokenize(c["text"]) for c in chunks]
        self._bm25 = BM25Okapi(self._corpus) if self._corpus else None

    def bm25_scores(self, query: str) -> np.ndarray:
        if not self._bm25:
            return np.array([])
        return self._bm25.get_scores(tokenize(query))

    @staticmethod
    def cosine_sim(a: List[float], b: List[float]) -> float:
        a_arr = np.array(a, dtype=np.float32)
        b_arr = np.array(b, dtype=np.float32)
        norm_a = np.linalg.norm(a_arr)
        norm_b = np.linalg.norm(b_arr)
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return float(np.dot(a_arr, b_arr) / (norm_a * norm_b))

    def rrf_fuse(
        self,
        bm25_ranks: List[int],
        dense_ranks: List[int],
        k: int = 60,
    ) -> List[Tuple[int, float]]:
        scores: Dict[int, float] = {}
        for rank, idx in enumerate(bm25_ranks):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank + 1)
        for rank, idx in enumerate(dense_ranks):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank + 1)
        return sorted(scores.items(), key=lambda x: x[1], reverse=True)


async def retrieve_hybrid(
    query: str,
    db: AsyncSession,
    top_k: int = None,
) -> List[Dict[str, Any]]:
    top_k_bm25 = settings.top_k_bm25
    top_k_dense = settings.top_k_dense
    final_k = top_k or settings.top_k_rerank

    query_embedding = await embed_query(query)

    rows = await db.execute(
        text(
            """
            SELECT id, document_id, chunk_index, text, language,
                   embedding::text AS emb_str,
                   1 - (embedding <=> :qvec::vector) AS cosine_score
            FROM document_chunks
            ORDER BY embedding <=> :qvec::vector
            LIMIT :k
            """
        ),
        {"qvec": f"[{','.join(map(str, query_embedding))}]", "k": top_k_dense},
    )
    dense_results = [dict(r._mapping) for r in rows]

    all_rows = await db.execute(
        text("SELECT id, document_id, chunk_index, text, language FROM document_chunks")
    )
    all_chunks = [dict(r._mapping) for r in all_rows]

    if not all_chunks:
        return []

    retriever = HybridRetriever(all_chunks)
    bm25_arr = retriever.bm25_scores(query)

    bm25_top_idx = np.argsort(bm25_arr)[::-1][:top_k_bm25].tolist()
    dense_id_set = {r["id"]: i for i, r in enumerate(dense_results)}
    all_id_to_idx = {c["id"]: i for i, c in enumerate(all_chunks)}

    dense_id_ranked = [r["id"] for r in dense_results]
    bm25_id_ranked = [all_chunks[i]["id"] for i in bm25_top_idx]

    fused = retriever.rrf_fuse(
        bm25_ranks=[all_id_to_idx[cid] for cid in bm25_id_ranked],
        dense_ranks=[all_id_to_idx[cid] for cid in dense_id_ranked],
    )

    results = []
    for chunk_idx, rrf_score in fused[:final_k]:
        chunk = all_chunks[chunk_idx]
        cosine = dense_id_set.get(chunk["id"])
        results.append(
            {
                "chunk_id": chunk["id"],
                "document_id": chunk["document_id"],
                "text": chunk["text"],
                "language": chunk["language"],
                "score": rrf_score,
                "cosine_score": dense_results[cosine]["cosine_score"] if cosine is not None else 0.0,
            }
        )

    logger.info("hybrid_retrieve | query_len=%d found=%d", len(query), len(results))
    return results
