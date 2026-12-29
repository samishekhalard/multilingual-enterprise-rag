import pytest
from app.utils.language_detect import detect_language, get_system_prompt


def test_detect_arabic():
    text = "مرحبا بكم في نظام استرجاع المعلومات متعدد اللغات"
    assert detect_language(text) == "ar"


def test_detect_russian():
    text = "Добро пожаловать в многоязычную систему поиска информации"
    assert detect_language(text) == "ru"


def test_detect_english():
    text = "Welcome to the multilingual information retrieval system"
    assert detect_language(text) == "en"


def test_detect_mixed_arabic_english():
    text = "مرحبا hello world كيف حالك"
    result = detect_language(text)
    assert result in ("ar", "en")


def test_detect_empty_string():
    assert detect_language("") == "en"


def test_system_prompt_arabic():
    prompt = get_system_prompt("ar")
    assert "العربية" in prompt or "عربي" in prompt or "السياق" in prompt


def test_system_prompt_russian():
    prompt = get_system_prompt("ru")
    assert "русском" in prompt or "контекст" in prompt


def test_system_prompt_english():
    prompt = get_system_prompt("en")
    assert "English" in prompt or "context" in prompt
