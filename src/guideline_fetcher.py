from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import requests

from src.cleaner import safe_slug
from src.config import (
    CR_API_BASE,
    CR_SITE_BASE,
    GUIDELINES_JSONL,
    MANUAL_URLS_FILE,
    RAW_DIR,
    TARGET_TOPICS,
    USER_AGENT,
    ensure_dirs,
)


@dataclass
class GuidelineRef:
    code_version: str
    title: str
    url: str
    source_row: dict


class MinzdravGuidelineFetcher:
    def __init__(self, timeout: int = 40) -> None:
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.timeout = timeout

    def _url(self, op: str) -> str:
        return f"{CR_API_BASE}/api.ashx?op={op}"

    def list_guidelines(self) -> list[dict]:
        payload = {
            "filters": [
                {
                    "fieldName": "status",
                    "filterType": 1,
                    "filterValueType": 2,
                    "value1": 0,
                    "value2": "",
                    "values": [],
                }
            ],
            "sortOption": {"fieldName": "publishdate", "sortType": 2},
            "pageSize": 1000,
            "currentPage": 1,
            "useANDoperator": True,
            "columns": [],
        }
        response = self.session.post(
            self._url("GetJsonClinrecsFilterV2"), json=payload, timeout=self.timeout
        )
        response.raise_for_status()
        data = response.json()
        return data.get("Data", [])

    def select_target_guidelines(
        self, rows: Iterable[dict], topics: list[str] | None = None, limit: int = 20
    ) -> list[GuidelineRef]:
        topics = [t.lower() for t in (topics or TARGET_TOPICS)]
        selected: list[GuidelineRef] = []
        seen: set[str] = set()

        preferred_ids = [
            "714_2",
            "654_2",
            "603_3",
            "359_3",
            "156_2",
            "62_3",
            "157_5",
            "154_4",
            "286_3",
            "290_2",
            "749_2",
            "724_2",
            "891_1",
            "159_2",
        ]
        by_id = {str(r.get("CodeVersion")): r for r in rows if r.get("CodeVersion")}
        for code_version in preferred_ids:
            row = by_id.get(code_version)
            if row:
                selected.append(self._row_to_ref(row))
                seen.add(code_version)
                if len(selected) >= limit:
                    return selected

        for row in rows:
            code_version = str(row.get("CodeVersion") or "")
            if not code_version or code_version in seen:
                continue
            haystack = " ".join(
                [
                    str(row.get("Name") or ""),
                    " ".join(m.get("MkbCode", "") for m in row.get("Mkbs") or []),
                    " ".join(m.get("MkbName", "") for m in row.get("Mkbs") or []),
                ]
            ).lower()
            if any(topic in haystack for topic in topics):
                selected.append(self._row_to_ref(row))
                seen.add(code_version)
            if len(selected) >= limit:
                break
        return selected

    def refs_from_manual_urls(self, path: Path = MANUAL_URLS_FILE) -> list[GuidelineRef]:
        if not path.exists():
            return []
        refs: list[GuidelineRef] = []
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            match = re.search(r"(?:view-cr|preview-cr)/([^/?#]+)", line)
            code_version = match.group(1) if match else line
            refs.append(
                GuidelineRef(
                    code_version=code_version,
                    title=f"КР {code_version}",
                    url=f"{CR_SITE_BASE}/preview-cr/{code_version}",
                    source_row={"manual": True, "CodeVersion": code_version},
                )
            )
        return refs

    def fetch_guideline(self, ref: GuidelineRef) -> dict:
        response = self.session.get(
            self._url("GetClinrec2"),
            params={"id": ref.code_version, "ssid": "undefined"},
            timeout=self.timeout,
        )
        response.raise_for_status()
        detail = response.json()
        title = detail.get("name") or ref.title
        slug = f"{safe_slug(ref.code_version)}_{safe_slug(title, 70)}"
        json_path = RAW_DIR / f"{slug}.json"
        json_path.write_text(json.dumps(detail, ensure_ascii=False, indent=2), encoding="utf-8")

        pdf_path = RAW_DIR / f"{slug}.pdf"
        pdf_downloaded = self.download_pdf(ref.code_version, pdf_path)

        raw_path = pdf_path if pdf_downloaded else json_path
        metadata = {
            "id": detail.get("id") or ref.code_version,
            "code": detail.get("code"),
            "version": detail.get("version"),
            "title": title,
            "url": f"{CR_SITE_BASE}/preview-cr/{ref.code_version}",
            "api_url": response.url,
            "date_created": detail.get("created") or ref.source_row.get("Created"),
            "date_published": detail.get("publish_date") or ref.source_row.get("PublishDateStr"),
            "mkb10": detail.get("mkbs") or [m.get("MkbCode") for m in ref.source_row.get("Mkbs", [])],
            "age_category": self._age_category(detail, ref.source_row),
            "status": self._status(detail.get("status", ref.source_row.get("Status"))),
            "application_status": detail.get("apply_status") or ref.source_row.get("ApplyStatus"),
            "npc_approved": detail.get("NPC_approved") or ref.source_row.get("NPC_approved"),
            "raw_json_path": str(json_path),
            "raw_file_path": str(raw_path),
            "raw_pdf_path": str(pdf_path) if pdf_downloaded else None,
            "processed_text_path": "",
            "source_type": "official_minzdrav_rf",
            "synthetic": False,
        }
        meta_path = RAW_DIR / f"{slug}.metadata.json"
        meta_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
        return metadata

    def download_pdf(self, code_version: str, path: Path) -> bool:
        response = self.session.get(
            self._url("GetClinrecPdf"), params={"id": code_version}, timeout=self.timeout
        )
        if response.status_code != 200 or not response.content:
            return False
        content_type = response.headers.get("content-type", "").lower()
        if b"%PDF" not in response.content[:16] and "pdf" not in content_type:
            return False
        path.write_bytes(response.content)
        return True

    def fetch_corpus(self, limit: int = 20, include_manual: bool = True) -> list[dict]:
        ensure_dirs()
        rows = self.list_guidelines()
        refs = self.select_target_guidelines(rows, limit=limit)
        if include_manual:
            existing = {r.code_version for r in refs}
            refs.extend(r for r in self.refs_from_manual_urls() if r.code_version not in existing)

        metadata: list[dict] = []
        for ref in refs[:limit]:
            try:
                metadata.append(self.fetch_guideline(ref))
            except Exception as exc:
                print(f"WARNING: failed to fetch {ref.code_version}: {exc}")

        GUIDELINES_JSONL.parent.mkdir(parents=True, exist_ok=True)
        with GUIDELINES_JSONL.open("w", encoding="utf-8") as fh:
            for row in metadata:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return metadata

    def _row_to_ref(self, row: dict) -> GuidelineRef:
        code_version = str(row.get("CodeVersion"))
        return GuidelineRef(
            code_version=code_version,
            title=row.get("Name") or f"КР {code_version}",
            url=f"{CR_SITE_BASE}/preview-cr/{code_version}",
            source_row=row,
        )

    @staticmethod
    def _age_category(detail: dict, row: dict) -> str:
        if detail.get("adult") and detail.get("child"):
            return "Взрослые, дети"
        if detail.get("adult"):
            return "Взрослые"
        if detail.get("child"):
            return "Дети"
        return row.get("AgeCategoryStr") or ""

    @staticmethod
    def _status(value: object) -> str:
        return "Действует" if value in (0, "0", None) else str(value)

