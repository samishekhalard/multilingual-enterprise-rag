import re
from typing import Literal

LangCode = Literal["ar", "ru", "en"]

_ARABIC_RE = re.compile(r"[؀-ۿݐ-ݿࢠ-ࣿ]")
_CYRILLIC_RE = re.compile(r"[Ѐ-ӿ]")


def detect_language(text: str) -> LangCode:
    sample = text[:500]
    arabic_ratio = len(_ARABIC_RE.findall(sample)) / max(len(sample), 1)
    cyrillic_ratio = len(_CYRILLIC_RE.findall(sample)) / max(len(sample), 1)

    if arabic_ratio > 0.15:
        return "ar"
    if cyrillic_ratio > 0.15:
        return "ru"
    return "en"


def get_system_prompt(lang: LangCode) -> str:
    prompts = {
        "ar": (
            "أنت مساعد ذكاء اصطناعي متخصص في تحليل الوثائق. "
            "أجب بالعربية بناءً على السياق المقدم فقط. "
            "إذا لم تجد الإجابة في السياق، قل ذلك بوضوح."
        ),
        "ru": (
            "Вы специализированный ИИ-ассистент для анализа документов. "
            "Отвечайте на русском языке, основываясь только на предоставленном контексте. "
            "Если ответ не найден в контексте, сообщите об этом."
        ),
        "en": (
            "You are a specialized AI assistant for document analysis. "
            "Answer in English based solely on the provided context. "
            "If the answer is not found in the context, state that clearly."
        ),
    }
    return prompts[lang]
