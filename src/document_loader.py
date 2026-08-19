from __future__ import annotations

import json
from pathlib import Path

from src.config import GUIDELINES_JSONL, PROCESSED_DIR


def read_jsonl(path: Path = GUIDELINES_JSONL) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def load_processed_documents(metadata_path: Path = GUIDELINES_JSONL) -> list[dict]:
    docs = []
    for meta in read_jsonl(metadata_path):
        if meta.get("synthetic"):
            continue
        text_path = Path(meta["processed_text_path"])
        if not text_path.is_absolute():
            text_path = PROCESSED_DIR / text_path
        if text_path.exists():
            docs.append({"metadata": meta, "text": text_path.read_text(encoding="utf-8")})
    return docs

