from __future__ import annotations


def citation_label(chunk: dict, number: int | None = None) -> str:
    meta = chunk.get("metadata", {})
    prefix = f"[{number}] " if number is not None else ""
    title = meta.get("title") or chunk.get("title") or "Клиническая рекомендация"
    section = chunk.get("section") or meta.get("section") or "фрагмент"
    return f"{prefix}{title}, {section}"


def format_source(chunk: dict, number: int) -> str:
    meta = chunk.get("metadata", {})
    url = meta.get("url") or ""
    label = citation_label(chunk, number)
    return f"{label}: {url}" if url else label

