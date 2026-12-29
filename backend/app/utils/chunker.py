import re
from typing import List

from app.core.config import get_settings

settings = get_settings()


def split_text(text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
    chunk_size = chunk_size or settings.chunk_size
    overlap = overlap or settings.chunk_overlap

    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []

    sentences = re.split(r"(?<=[.!?؟۔\n])\s+", text)

    chunks: List[str] = []
    current = ""
    for sent in sentences:
        if len(current) + len(sent) + 1 <= chunk_size:
            current = (current + " " + sent).strip()
        else:
            if current:
                chunks.append(current)
            if len(sent) > chunk_size:
                for i in range(0, len(sent), chunk_size - overlap):
                    chunks.append(sent[i : i + chunk_size])
            else:
                current = sent

    if current:
        chunks.append(current)

    return [c for c in chunks if len(c.strip()) > 20]


def count_tokens(text: str) -> int:
    return len(text.split())
