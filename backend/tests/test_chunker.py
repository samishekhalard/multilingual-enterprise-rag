import pytest
from app.utils.chunker import split_text, count_tokens


def test_split_basic_english():
    text = "This is sentence one. This is sentence two. This is sentence three."
    chunks = split_text(text, chunk_size=100, overlap=10)
    assert len(chunks) >= 1
    for chunk in chunks:
        assert len(chunk) <= 110


def test_split_arabic():
    text = "هذا هو النص الأول. هذا هو النص الثاني. هذا هو النص الثالث."
    chunks = split_text(text, chunk_size=100, overlap=10)
    assert len(chunks) >= 1


def test_split_russian():
    text = "Это первое предложение. Это второе предложение. Это третье предложение."
    chunks = split_text(text, chunk_size=100, overlap=10)
    assert len(chunks) >= 1


def test_split_long_text():
    text = " ".join(["word"] * 2000)
    chunks = split_text(text, chunk_size=512, overlap=64)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) > 0


def test_split_empty():
    chunks = split_text("", chunk_size=512)
    assert chunks == []


def test_split_very_short():
    chunks = split_text("Hi", chunk_size=512)
    assert chunks == []


def test_count_tokens():
    text = "hello world foo bar"
    assert count_tokens(text) == 4


def test_count_tokens_empty():
    assert count_tokens("") == 0


def test_no_placeholder_chunks():
    text = "Real content here. " * 50
    chunks = split_text(text, chunk_size=200, overlap=20)
    for chunk in chunks:
        assert "TODO" not in chunk
        assert "placeholder" not in chunk.lower()
