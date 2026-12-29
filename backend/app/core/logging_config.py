import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

LOG_DIR = Path("/tmp/rag_logs")
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("rag")

_query_log_path = LOG_DIR / "queries.jsonl"


def log_query_event(
    query: str,
    language: str,
    retrieved_count: int,
    latency_ms: float,
    input_tokens: int,
    output_tokens: int,
    model: str,
    session_id: Optional[str] = None,
):
    record = {
        "ts": datetime.utcnow().isoformat(),
        "session_id": session_id,
        "query_len": len(query),
        "language": language,
        "retrieved_count": retrieved_count,
        "latency_ms": round(latency_ms, 2),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "model": model,
    }
    with open(_query_log_path, "a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    logger.info(
        "query | lang=%s latency=%.0fms tokens_in=%d tokens_out=%d",
        language,
        latency_ms,
        input_tokens,
        output_tokens,
    )


class Timer:
    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, *_):
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000
