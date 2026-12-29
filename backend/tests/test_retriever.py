import pytest
import numpy as np
from app.rag.retriever import HybridRetriever, tokenize


def make_chunks(texts):
    return [
        {"id": i, "document_id": 1, "text": t, "language": "en"}
        for i, t in enumerate(texts)
    ]


def test_tokenize_english():
    tokens = tokenize("hello world foo bar")
    assert "hello" in tokens
    assert "world" in tokens


def test_tokenize_arabic():
    tokens = tokenize("مرحبا بالعالم")
    assert len(tokens) >= 1


def test_tokenize_russian():
    tokens = tokenize("Привет мир")
    assert len(tokens) >= 1


def test_bm25_scores_shape():
    texts = ["The cat sat on the mat", "The dog barked loudly", "Python is a programming language"]
    chunks = make_chunks(texts)
    retriever = HybridRetriever(chunks)
    scores = retriever.bm25_scores("cat mat")
    assert len(scores) == 3
    assert scores[0] > scores[1]


def test_bm25_scores_empty_corpus():
    retriever = HybridRetriever([])
    scores = retriever.bm25_scores("query")
    assert len(scores) == 0


def test_cosine_sim_identical():
    v = [1.0, 0.0, 0.0]
    assert HybridRetriever.cosine_sim(v, v) == pytest.approx(1.0, abs=1e-5)


def test_cosine_sim_orthogonal():
    a = [1.0, 0.0, 0.0]
    b = [0.0, 1.0, 0.0]
    assert HybridRetriever.cosine_sim(a, b) == pytest.approx(0.0, abs=1e-5)


def test_cosine_sim_zero_vector():
    a = [0.0, 0.0, 0.0]
    b = [1.0, 0.0, 0.0]
    assert HybridRetriever.cosine_sim(a, b) == 0.0


def test_rrf_fuse_basic():
    chunks = make_chunks(["a", "b", "c"])
    retriever = HybridRetriever(chunks)
    bm25_ranks = [0, 1, 2]
    dense_ranks = [2, 0, 1]
    fused = retriever.rrf_fuse(bm25_ranks, dense_ranks)
    assert len(fused) > 0
    scores = [s for _, s in fused]
    assert scores == sorted(scores, reverse=True)


def test_rrf_fuse_consistent_winner():
    chunks = make_chunks(["a", "b", "c"])
    retriever = HybridRetriever(chunks)
    fused = retriever.rrf_fuse([0, 1, 2], [0, 1, 2])
    top_idx = fused[0][0]
    assert top_idx == 0
