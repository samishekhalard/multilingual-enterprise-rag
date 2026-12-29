"""
RAGAS-based evaluation for multilingual-enterprise-rag.

Runs faithfulness + answer relevancy against a small ground-truth dataset
using the local Ollama LLM as the judge model.
"""

import asyncio
import json
import time
from pathlib import Path
from typing import List, Dict

import httpx

OLLAMA_URL = "http://localhost:11434"
LLM_MODEL = "qwen2.5:7b"
RESULTS_FILE = Path(__file__).parent / "eval_results.json"

EVAL_SET: List[Dict] = [
    {
        "question": "What is retrieval-augmented generation?",
        "context": (
            "Retrieval-Augmented Generation (RAG) is a technique that enhances large language "
            "models by retrieving relevant documents from an external knowledge base before "
            "generating a response, improving factual accuracy and reducing hallucinations."
        ),
        "reference": "RAG combines retrieval of relevant documents with LLM generation to improve factual accuracy.",
    },
    {
        "question": "ما هو الذكاء الاصطناعي؟",
        "context": (
            "الذكاء الاصطناعي هو فرع من علوم الحاسوب يهدف إلى إنشاء أنظمة قادرة على أداء "
            "مهام تتطلب عادةً الذكاء البشري، مثل التعلم والتفكير والإدراك والترجمة."
        ),
        "reference": "الذكاء الاصطناعي هو علم يسعى لجعل الآلات تؤدي مهام تشبه القدرات البشرية.",
    },
    {
        "question": "Что такое векторная база данных?",
        "context": (
            "Векторная база данных — это система хранения и поиска данных, оптимизированная "
            "для работы с высокоразмерными векторными представлениями (эмбеддингами). "
            "Она обеспечивает эффективный поиск ближайших соседей по семантическому сходству."
        ),
        "reference": "Векторная БД хранит эмбеддинги и позволяет быстро находить семантически похожие векторы.",
    },
]


async def call_llm(prompt: str) -> str:
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(
            f"{OLLAMA_URL}/api/generate",
            json={"model": LLM_MODEL, "prompt": prompt, "stream": False, "options": {"temperature": 0}},
        )
        r.raise_for_status()
        return r.json().get("response", "").strip()


async def score_faithfulness(answer: str, context: str) -> float:
    prompt = (
        f"Context: {context}\n\nAnswer: {answer}\n\n"
        "Rate on a scale 0-1 how faithful the answer is to the context (1=fully supported). "
        "Reply with ONLY a number between 0 and 1."
    )
    raw = await call_llm(prompt)
    try:
        return min(1.0, max(0.0, float(raw.split()[0])))
    except Exception:
        return 0.0


async def score_answer_relevancy(question: str, answer: str) -> float:
    prompt = (
        f"Question: {question}\n\nAnswer: {answer}\n\n"
        "Rate on a scale 0-1 how relevant the answer is to the question (1=perfectly relevant). "
        "Reply with ONLY a number between 0 and 1."
    )
    raw = await call_llm(prompt)
    try:
        return min(1.0, max(0.0, float(raw.split()[0])))
    except Exception:
        return 0.0


async def generate_answer(question: str, context: str) -> tuple[str, float]:
    start = time.perf_counter()
    prompt = (
        f"Answer the following question based solely on the context provided.\n"
        f"Context: {context}\nQuestion: {question}\nAnswer:"
    )
    answer = await call_llm(prompt)
    latency = (time.perf_counter() - start) * 1000
    return answer, latency


async def run_eval():
    print("Running RAGAS-style evaluation with Ollama judge...")
    results = []

    for item in EVAL_SET:
        answer, latency_ms = await generate_answer(item["question"], item["context"])
        faith = await score_faithfulness(answer, item["context"])
        relevancy = await score_answer_relevancy(item["question"], answer)

        result = {
            "question": item["question"],
            "answer": answer,
            "faithfulness": faith,
            "answer_relevancy": relevancy,
            "latency_ms": round(latency_ms, 1),
        }
        results.append(result)
        print(f"  Q: {item['question'][:60]}…")
        print(f"  Faithfulness: {faith:.2f}  Relevancy: {relevancy:.2f}  Latency: {latency_ms:.0f}ms")

    avg_faith = sum(r["faithfulness"] for r in results) / len(results)
    avg_rel = sum(r["answer_relevancy"] for r in results) / len(results)
    avg_lat = sum(r["latency_ms"] for r in results) / len(results)

    summary = {
        "avg_faithfulness": round(avg_faith, 3),
        "avg_answer_relevancy": round(avg_rel, 3),
        "avg_latency_ms": round(avg_lat, 1),
        "num_samples": len(results),
        "results": results,
    }

    RESULTS_FILE.write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"\nSummary:")
    print(f"  Faithfulness:      {avg_faith:.3f}")
    print(f"  Answer Relevancy:  {avg_rel:.3f}")
    print(f"  Avg Latency:       {avg_lat:.0f} ms")
    print(f"\nFull results saved to {RESULTS_FILE}")
    return summary


if __name__ == "__main__":
    asyncio.run(run_eval())
