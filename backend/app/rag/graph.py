from typing import Any, Dict, List, Optional, TypedDict

import httpx
from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging_config import Timer, logger
from app.rag.reranker import rerank
from app.rag.retriever import retrieve_hybrid
from app.utils.language_detect import detect_language, get_system_prompt

settings = get_settings()


class RAGState(TypedDict):
    query: str
    language: str
    context_chunks: List[Dict[str, Any]]
    answer: str
    input_tokens: int
    output_tokens: int
    model_used: str
    latency_ms: float
    db: Any
    top_k: int
    session_id: Optional[str]


async def detect_lang_node(state: RAGState) -> RAGState:
    lang = detect_language(state["query"])
    return {**state, "language": lang}


async def retrieve_node(state: RAGState) -> RAGState:
    db: AsyncSession = state["db"]
    chunks = await retrieve_hybrid(state["query"], db, top_k=state.get("top_k", 10))
    return {**state, "context_chunks": chunks}


async def rerank_node(state: RAGState) -> RAGState:
    ranked = rerank(state["query"], state["context_chunks"], top_k=state.get("top_k", 5))
    return {**state, "context_chunks": ranked}


async def _call_ollama(query: str, context: str, lang: str) -> Dict[str, Any]:
    system_prompt = get_system_prompt(lang)
    prompt = f"{system_prompt}\n\nContext:\n{context}\n\nQuestion: {query}\n\nAnswer:"

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(
            f"{settings.ollama_base_url}/api/generate",
            json={
                "model": settings.ollama_llm_model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.1, "num_predict": 512},
            },
        )
        response.raise_for_status()
        data = response.json()
        return {
            "answer": data.get("response", "").strip(),
            "input_tokens": data.get("prompt_eval_count", len(prompt.split())),
            "output_tokens": data.get("eval_count", 0),
            "model": settings.ollama_llm_model,
        }


async def _call_groq(query: str, context: str, lang: str) -> Dict[str, Any]:
    if not settings.groq_api_key:
        raise ValueError("No Groq API key configured")

    system_prompt = get_system_prompt(lang)
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"},
    ]
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.groq_api_key}"},
            json={"model": settings.groq_model, "messages": messages, "temperature": 0.1},
        )
        response.raise_for_status()
        data = response.json()
        choice = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        return {
            "answer": choice.strip(),
            "input_tokens": usage.get("prompt_tokens", 0),
            "output_tokens": usage.get("completion_tokens", 0),
            "model": settings.groq_model,
        }


async def generate_node(state: RAGState) -> RAGState:
    chunks = state["context_chunks"]
    if not chunks:
        return {
            **state,
            "answer": "No relevant documents found to answer your question.",
            "input_tokens": 0,
            "output_tokens": 0,
            "model_used": "none",
            "latency_ms": 0.0,
        }

    context = "\n\n---\n\n".join(
        f"[Source {i+1}]: {c['text']}" for i, c in enumerate(chunks[:5])
    )

    with Timer() as t:
        try:
            result = await _call_ollama(state["query"], context, state["language"])
        except Exception as e:
            logger.warning("Ollama failed (%s), trying Groq fallback", e)
            try:
                result = await _call_groq(state["query"], context, state["language"])
            except Exception as e2:
                logger.error("All LLM backends failed: %s", e2)
                result = {
                    "answer": "Service temporarily unavailable. Please try again.",
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "model": "fallback",
                }

    return {
        **state,
        "answer": result["answer"],
        "input_tokens": result["input_tokens"],
        "output_tokens": result["output_tokens"],
        "model_used": result["model"],
        "latency_ms": t.elapsed_ms,
    }


def build_rag_graph() -> StateGraph:
    workflow = StateGraph(RAGState)

    workflow.add_node("detect_language", detect_lang_node)
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("rerank", rerank_node)
    workflow.add_node("generate", generate_node)

    workflow.set_entry_point("detect_language")
    workflow.add_edge("detect_language", "retrieve")
    workflow.add_edge("retrieve", "rerank")
    workflow.add_edge("rerank", "generate")
    workflow.add_edge("generate", END)

    return workflow.compile()


_rag_app = None


def get_rag_app():
    global _rag_app
    if _rag_app is None:
        _rag_app = build_rag_graph()
    return _rag_app
