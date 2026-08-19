from __future__ import annotations

import re


def detect_section(lines: list[str], fallback: str = "Без раздела") -> str:
    for line in reversed(lines):
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return fallback


def chunk_text(text: str, chunk_size: int = 1200, overlap: int = 180) -> list[dict]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[dict] = []
    buf: list[str] = []
    buf_len = 0
    section_lines: list[str] = []

    def flush() -> None:
        nonlocal buf, buf_len
        if not buf:
            return
        joined = "\n\n".join(buf).strip()
        chunks.append({"text": joined, "section": detect_section(section_lines)})
        tail = joined[-overlap:] if overlap > 0 else ""
        buf = [tail] if tail else []
        buf_len = len(tail)

    for para in paragraphs:
        section_lines.append(para)
        if buf_len + len(para) > chunk_size:
            flush()
        buf.append(para)
        buf_len += len(para)
    flush()
    return chunks

