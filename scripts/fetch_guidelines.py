from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import DEFAULT_FETCH_LIMIT
from src.guideline_fetcher import MinzdravGuidelineFetcher


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch Russian clinical guidelines from cr.minzdrav.gov.ru")
    parser.add_argument("--limit", type=int, default=DEFAULT_FETCH_LIMIT)
    args = parser.parse_args()

    fetcher = MinzdravGuidelineFetcher()
    metadata = fetcher.fetch_corpus(limit=args.limit)
    print(f"Fetched {len(metadata)} guideline(s).")
    for row in metadata:
        print(f"- {row['id']}: {row['title']}")


if __name__ == "__main__":
    main()
