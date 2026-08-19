from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import faiss
from rank_bm25 import BM25Okapi

from src.chunking import chunk_text
from src.config import BM25_FILE, CHUNKS_FILE, INDEX_FILE, ensure_dirs
from src.document_loader import load_processed_documents
from src.embeddings import Embedder
from src.retriever import tokenize


def main() -> None:
    ensure_dirs()
    docs = load_processed_documents()
    if not docs:
        raise SystemExit("No processed documents found. Run python scripts/process_guidelines.py first.")

    chunks = []
    for doc in docs:
        meta = doc["metadata"]
        for idx, chunk in enumerate(chunk_text(doc["text"]), start=1):
            chunks.append(
                {
                    "chunk_id": f"{meta['id']}::chunk-{idx}",
                    "chunk_number": idx,
                    "section": chunk["section"],
                    "text": chunk["text"],
                    "metadata": {
                        "title": meta["title"],
                        "url": meta["url"],
                        "mkb10": meta.get("mkb10") or [],
                        "age_category": meta.get("age_category") or "",
                        "status": meta.get("status") or "",
                        "application_status": meta.get("application_status") or "",
                        "raw_file_path": meta.get("raw_file_path") or "",
                        "processed_text_path": meta.get("processed_text_path") or "",
                    },
                }
            )

    embedder = Embedder()
    vectors = embedder.encode_passages([c["text"] for c in chunks])
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    faiss.write_index(index, str(INDEX_FILE))

    with CHUNKS_FILE.open("w", encoding="utf-8") as fh:
        for chunk in chunks:
            fh.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    bm25 = BM25Okapi([tokenize(c["text"]) for c in chunks])
    with BM25_FILE.open("wb") as fh:
        pickle.dump(bm25, fh)

    print(f"Indexed {len(docs)} document(s), {len(chunks)} chunk(s).")


if __name__ == "__main__":
    main()
