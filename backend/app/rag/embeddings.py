import asyncio
from typing import List

import httpx

from app.core.config import get_settings
from app.core.logging_config import logger

settings = get_settings()

_client: httpx.AsyncClient | None = None


def get_http_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(timeout=60.0)
    return _client


async def embed_texts(texts: List[str]) -> List[List[float]]:
    client = get_http_client()
    embeddings = []
    for text in texts:
        try:
            response = await client.post(
                f"{settings.ollama_base_url}/api/embeddings",
                json={"model": settings.ollama_embed_model, "prompt": text},
            )
            response.raise_for_status()
            data = response.json()
            embeddings.append(data["embedding"])
        except Exception as e:
            logger.warning("Embedding failed for text, using zero vector: %s", e)
            embeddings.append([0.0] * settings.embed_dim)
    return embeddings


async def embed_query(query: str) -> List[float]:
    result = await embed_texts([query])
    return result[0]


async def embed_texts_batch(texts: List[str], batch_size: int = 8) -> List[List[float]]:
    all_embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        batch_embeddings = await asyncio.gather(
            *[embed_texts([t]) for t in batch]
        )
        for emb_list in batch_embeddings:
            all_embeddings.extend(emb_list)
    return all_embeddings
