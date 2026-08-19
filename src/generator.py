from __future__ import annotations

import re

from openai import OpenAI

from src.citations import format_source
from src.config import OPENAI_API_KEY, OPENAI_MODEL
from src.prompts import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE


DIAGNOSTIC_HINTS = [
    "пневмони",
    "хобл",
    "астм",
    "сердечн",
    "гипертенз",
    "коронар",
    "инфаркт",
    "диабет",
    "грипп",
    "орви",
    "бронхит",
    "тромбоэмбол",
]

QUESTION_PATTERNS = [
    "анамнез",
    "жалоб",
    "симптом",
    "фактор",
    "курение",
    "аллерг",
    "лекар",
    "сатурац",
    "одыш",
    "боль",
]

TEST_PATTERNS = [
    "рентген",
    "кт",
    "электрокарди",
    "экг",
    "анализ",
    "кров",
    "мокрот",
    "сатурац",
    "спирометр",
    "глюкоз",
    "тропонин",
    "d-димер",
]

RED_FLAG_PATTERNS = [
    "неотлож",
    "госпитал",
    "угрожа",
    "дыхательн",
    "сатурац",
    "шок",
    "боль в груди",
    "нарушение сознания",
    "тяжел",
]


def generate_answer(case: str, chunks: list[dict], mode: str = "local/template") -> str:
    if not chunks or max(c.get("score", c.get("hybrid_score", 0.0)) for c in chunks) < 0.08:
        return (
            "В загруженном корпусе недостаточно релевантных фрагментов КР для осторожного ответа. "
            "Нужно расширить корпус или уточнить запрос. Поиск ограничен локально загруженными КР РФ."
        )
    if mode == "OpenAI API" and OPENAI_API_KEY:
        return _openai_answer(case, chunks)
    return _template_answer(case, chunks)


def _openai_answer(case: str, chunks: list[dict]) -> str:
    client = OpenAI(api_key=OPENAI_API_KEY)
    context = "\n\n".join(
        f"[{idx}] {format_source(chunk, idx)}\n{chunk['text'][:1800]}"
        for idx, chunk in enumerate(chunks, start=1)
    )
    prompt = USER_PROMPT_TEMPLATE.format(case=case, context=context)
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
        temperature=0.1,
    )
    return response.choices[0].message.content or ""


def _template_answer(case: str, chunks: list[dict]) -> str:
    diagnostic = _extract_lines(chunks, DIAGNOSTIC_HINTS, limit=5)
    questions = _extract_lines(chunks, QUESTION_PATTERNS, limit=5)
    tests = _extract_lines(chunks, TEST_PATTERNS, limit=7)
    red_flags = _extract_lines(chunks, RED_FLAG_PATTERNS, limit=5)
    case_support = _case_support(case, chunks)
    sources = "\n".join(f"- {format_source(chunk, idx)}" for idx, chunk in enumerate(chunks, start=1))

    return f"""По найденным фрагментам КР релевантны следующие направления. Это не окончательный диагноз и не назначение лечения.

1. Возможные диагностические направления
{_bullets(diagnostic, 'Следует рассмотреть состояния, описанные в найденных КР; точнее корпус не дает уверенно сузить направление.')}

2. Признаки из кейса, которые это поддерживают
{_bullets(case_support, 'Нужна более подробная клиническая информация; найденные фрагменты сами по себе не подтверждают диагноз.')}

3. Что нужно уточнить
{_bullets(questions, 'Следует уточнить анамнез, динамику симптомов, сопутствующие заболевания, лекарства и факторы риска.')}

4. Какие обследования упоминаются в найденных КР
{_bullets(tests, 'В найденных фрагментах недостаточно явных упоминаний обследований.')}

5. Красные флаги / поводы для срочного направления
{_bullets(red_flags, 'Нужно оценить тяжесть состояния; в найденных фрагментах мало прямых указаний на красные флаги.')}

6. Ограничения ответа
- Поиск ограничен загруженными КР РФ и качеством парсинга HTML/PDF.
- Каждый пункт выше опирается на найденные фрагменты; при сомнении нужно открыть источник и проверить контекст.
- Система не является медицинским изделием и не заменяет клиническое решение врача.

7. Источники
{sources}
"""


def _extract_lines(chunks: list[dict], patterns: list[str], limit: int) -> list[str]:
    results: list[str] = []
    for idx, chunk in enumerate(chunks, start=1):
        sentences = re.split(r"(?<=[.!?])\s+|\n+", chunk["text"])
        for sent in sentences:
            clean = sent.strip()
            if 40 <= len(clean) <= 320 and any(p in clean.lower() for p in patterns):
                results.append(f"{clean} [{idx}]")
                break
        if len(results) >= limit:
            break
    return results


def _case_support(case: str, chunks: list[dict]) -> list[str]:
    terms = set(re.findall(r"[а-яёa-z0-9]{4,}", case.lower()))
    items = []
    for idx, chunk in enumerate(chunks, start=1):
        overlap = sorted(t for t in terms if t in chunk["text"].lower())
        if overlap:
            items.append(f"Совпадающие признаки/термины: {', '.join(overlap[:8])} [{idx}]")
        if len(items) >= 4:
            break
    return items


def _bullets(items: list[str], fallback: str) -> str:
    values = items or [fallback]
    return "\n".join(f"- {item}" for item in values)

