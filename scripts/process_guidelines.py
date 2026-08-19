from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.cleaner import clean_text, safe_slug
from src.config import GUIDELINES_JSONL, PROCESSED_DIR, ensure_dirs
from src.html_parser import sections_to_text
from src.pdf_parser import extract_pdf_text


def extract_from_json(raw_json_path: Path) -> str:
    data = json.loads(raw_json_path.read_text(encoding="utf-8"))
    sections = data.get("obj", {}).get("sections", [])
    return sections_to_text(sections)


def main() -> None:
    ensure_dirs()
    rows = []
    if not GUIDELINES_JSONL.exists():
        raise SystemExit("No metadata found. Run python scripts/fetch_guidelines.py first.")

    for line in GUIDELINES_JSONL.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        meta = json.loads(line)
        raw_json = Path(meta.get("raw_json_path") or "")
        raw_pdf = Path(meta.get("raw_pdf_path") or "")

        text = ""
        if raw_json.exists():
            text = extract_from_json(raw_json)
        if len(text) < 1000 and raw_pdf.exists():
            text = extract_pdf_text(raw_pdf)

        text = clean_text(text)
        if not text:
            print(f"WARNING: empty text for {meta.get('id')}")
            continue
        out_path = PROCESSED_DIR / f"{safe_slug(meta.get('id', 'guideline'))}_{safe_slug(meta.get('title', 'kr'), 80)}.txt"
        out_path.write_text(text, encoding="utf-8")
        meta["processed_text_path"] = str(out_path)
        rows.append(meta)

    with GUIDELINES_JSONL.open("w", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Processed {len(rows)} guideline(s).")


if __name__ == "__main__":
    main()
