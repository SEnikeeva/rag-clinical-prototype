from __future__ import annotations

import re


def clean_text(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"^\s+$", "", text, flags=re.MULTILINE)
    return text.strip()


def safe_slug(value: str, max_len: int = 90) -> str:
    value = value.lower()
    value = re.sub(r"[^0-9a-zа-яё_ -]+", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\s+", "_", value).strip("_")
    return value[:max_len] or "guideline"

