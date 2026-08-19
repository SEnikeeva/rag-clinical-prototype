from __future__ import annotations

import json
import pickle
import re
from pathlib import Path

import faiss
import numpy as np
from rank_bm25 import BM25Okapi

from src.config import BM25_FILE, CHUNKS_FILE, INDEX_FILE
from src.embeddings import Embedder


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zа-яё0-9]+", text.lower(), flags=re.IGNORECASE)


class Retriever:
    def __init__(
        self,
        index_path: Path = INDEX_FILE,
        chunks_path: Path = CHUNKS_FILE,
        bm25_path: Path = BM25_FILE,
    ) -> None:
        if not index_path.exists() or not chunks_path.exists():
            raise FileNotFoundError("Index is missing. Run python scripts/build_index.py first.")
        self.index = faiss.read_index(str(index_path))
        self.chunks = [
            json.loads(line)
            for line in chunks_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.embedder = Embedder()
        self.bm25 = None
        if bm25_path.exists():
            with bm25_path.open("rb") as fh:
                self.bm25 = pickle.load(fh)

    def search(
        self,
        query: str,
        top_k: int = 6,
        mode: str = "hybrid",
        filters: dict | None = None,
    ) -> list[dict]:
        filters = filters or {}
        candidates = self._vector_search(query, max(top_k * 4, 20))
        if mode == "hybrid" and self.bm25 is not None:
            candidates = self._merge(candidates, self._bm25_search(query, max(top_k * 4, 20)))
        filtered = [item for item in candidates if self._passes_filters(item, filters)]
        return filtered[:top_k]

    def _vector_search(self, query: str, top_k: int) -> list[dict]:
        vector = self.embedder.encode_query(query).reshape(1, -1).astype("float32")
        scores, idxs = self.index.search(vector, min(top_k, len(self.chunks)))
        results = []
        for score, idx in zip(scores[0], idxs[0]):
            if idx < 0:
                continue
            chunk = dict(self.chunks[int(idx)])
            chunk["score"] = float(score)
            chunk["retrieval"] = "vector"
            results.append(chunk)
        return results

    def _bm25_search(self, query: str, top_k: int) -> list[dict]:
        scores = np.asarray(self.bm25.get_scores(tokenize(query)), dtype=float)
        if scores.size == 0:
            return []
        idxs = scores.argsort()[::-1][:top_k]
        max_score = float(scores[idxs[0]]) if len(idxs) else 1.0
        results = []
        for idx in idxs:
            chunk = dict(self.chunks[int(idx)])
            chunk["score"] = float(scores[idx] / max(max_score, 1e-9))
            chunk["retrieval"] = "bm25"
            results.append(chunk)
        return results

    @staticmethod
    def _merge(vector_results: list[dict], bm25_results: list[dict]) -> list[dict]:
        merged: dict[str, dict] = {}
        for rank, item in enumerate(vector_results, start=1):
            key = item["chunk_id"]
            merged[key] = item
            merged[key]["hybrid_score"] = merged[key].get("hybrid_score", 0.0) + 1 / (60 + rank)
        for rank, item in enumerate(bm25_results, start=1):
            key = item["chunk_id"]
            if key not in merged:
                merged[key] = item
            merged[key]["hybrid_score"] = merged[key].get("hybrid_score", 0.0) + 1 / (60 + rank)
        return sorted(merged.values(), key=lambda x: x.get("hybrid_score", x.get("score", 0)), reverse=True)

    @staticmethod
    def _passes_filters(item: dict, filters: dict) -> bool:
        meta = item.get("metadata", {})
        age = filters.get("age_category")
        topic = filters.get("topic")
        if age and age != "Все" and age not in (meta.get("age_category") or ""):
            return False
        if topic and topic != "Все":
            haystack = f"{meta.get('title', '')} {' '.join(meta.get('mkb10') or [])}".lower()
            if topic.lower() not in haystack:
                return False
        return True

