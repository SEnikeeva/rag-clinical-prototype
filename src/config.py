from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw_guidelines"
PROCESSED_DIR = DATA_DIR / "processed_guidelines"
METADATA_DIR = DATA_DIR / "metadata"
DEMO_DIR = DATA_DIR / "demo_guidelines"
INDEX_DIR = DATA_DIR / "index"

GUIDELINES_JSONL = METADATA_DIR / "guidelines.jsonl"
MANUAL_URLS_FILE = METADATA_DIR / "manual_guideline_urls.txt"
INDEX_FILE = INDEX_DIR / "faiss.index"
CHUNKS_FILE = INDEX_DIR / "chunks.jsonl"
BM25_FILE = INDEX_DIR / "bm25.pkl"

CR_SITE_BASE = "https://cr.minzdrav.gov.ru"
CR_API_BASE = "https://apicr.minzdrav.gov.ru"
USER_AGENT = "rag-clinical-prototype/0.1 (+local research prototype)"

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

DEFAULT_FETCH_LIMIT = int(os.getenv("CR_FETCH_LIMIT", "20"))

TARGET_TOPICS = [
    "пневмония",
    "хроническая обструктивная болезнь легких",
    "бронхиальная астма",
    "хроническая сердечная недостаточность",
    "артериальная гипертензия",
    "острый коронарный синдром",
    "инфаркт миокарда",
    "сахарный диабет",
    "грипп",
    "орви",
    "острый бронхит",
    "тромбоэмбол",
    "легочная гипертензия",
]


def ensure_dirs() -> None:
    for path in [RAW_DIR, PROCESSED_DIR, METADATA_DIR, DEMO_DIR, INDEX_DIR]:
        path.mkdir(parents=True, exist_ok=True)

