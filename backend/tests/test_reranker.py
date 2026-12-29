import pytest
from unittest.mock import patch, MagicMock
from app.rag.reranker import rerank


def mock_cross_encoder_predict(pairs):
    scores = []
    for query, text in pairs:
        if query.lower() in text.lower():
            scores.append(0.9)
        else:
            scores.append(0.1)
    return scores


@patch("app.rag.reranker.get_reranker")
def test_rerank_orders_by_score(mock_get_reranker):
    mock_model = MagicMock()
    mock_model.predict.side_effect = mock_cross_encoder_predict
    mock_get_reranker.return_value = mock_model

    chunks = [
        {"chunk_id": 1, "document_id": 1, "text": "Python is used for machine learning", "language": "en", "score": 0.5},
        {"chunk_id": 2, "document_id": 1, "text": "The weather is nice today", "language": "en", "score": 0.4},
        {"chunk_id": 3, "document_id": 1, "text": "Python programming language features", "language": "en", "score": 0.3},
    ]
    result = rerank("Python", chunks, top_k=3)
    assert len(result) == 3
    assert result[0]["rank"] == 1
    assert result[0]["score"] >= result[1]["score"]
    assert result[1]["score"] >= result[2]["score"]


@patch("app.rag.reranker.get_reranker")
def test_rerank_respects_top_k(mock_get_reranker):
    mock_model = MagicMock()
    mock_model.predict.return_value = [0.9, 0.8, 0.7, 0.6, 0.5]
    mock_get_reranker.return_value = mock_model

    chunks = [
        {"chunk_id": i, "document_id": 1, "text": f"chunk {i}", "language": "en", "score": 0.5}
        for i in range(5)
    ]
    result = rerank("query", chunks, top_k=3)
    assert len(result) == 3


@patch("app.rag.reranker.get_reranker")
def test_rerank_empty_input(mock_get_reranker):
    mock_get_reranker.return_value = MagicMock()
    result = rerank("query", [])
    assert result == []


@patch("app.rag.reranker.get_reranker")
def test_rerank_ranks_assigned_sequentially(mock_get_reranker):
    mock_model = MagicMock()
    mock_model.predict.return_value = [0.5, 0.9, 0.1]
    mock_get_reranker.return_value = mock_model

    chunks = [
        {"chunk_id": i, "document_id": 1, "text": f"text {i}", "language": "en", "score": 0.5}
        for i in range(3)
    ]
    result = rerank("query", chunks, top_k=3)
    for i, r in enumerate(result):
        assert r["rank"] == i + 1
