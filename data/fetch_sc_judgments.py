"""
fetch_sc_judgments.py
---------------------
Downloads Supreme Court judgments (2020–2024) using the bharat-courts package.

API used: JudgmentSearchClient (live portal: judgments.ecourts.gov.in)
  - court_type="3"  → Supreme Court  (court_type="2" is High Courts)
  - Searches by year keyword, paginates through all results
  - Saves each page of results as JSON into data/sc_judgments/<year>/

Note: The live portal uses CAPTCHA. bharat-courts solves it automatically
using OCR. If CAPTCHA solving fails repeatedly, run:
    pip install 'bharat-courts[ocr]'

Usage:
    python data\fetch_sc_judgments.py

Requirements:
    pip install bharat-courts
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime

# ── Config ────────────────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent / "sc_judgments"
YEARS      = range(2020, 2025)   # 2020, 2021, 2022, 2023, 2024
COURT_TYPE = "3"                 # "3" = Supreme Court of India
PAGE_SIZE  = 25                  # portal supports 10/25/50/100/1000


def setup_dirs():
    for year in YEARS:
        (BASE_DIR / str(year)).mkdir(parents=True, exist_ok=True)


def judgment_to_dict(j) -> dict:
    """Convert a JudgmentResult to a plain serialisable dict."""
    return {
        "case_number":   j.case_number,
        "title":         j.title,
        "court_name":    j.court_name,
        "judges":        list(j.judges) if j.judges else [],
        "judgment_date": j.judgment_date.isoformat() if j.judgment_date else None,
        "citation":      j.citation,
        "pdf_url":       j.pdf_url,
        "source_id":     j.source_id,
        "metadata":      j.metadata or {},
    }


async def fetch_year(client, year: int) -> int:
    """Search SC judgments for one year and save page-by-page JSON files."""
    year_dir  = BASE_DIR / str(year)
    search_q  = str(year)          # year as keyword gets year-tagged judgments
    saved     = 0

    print(f"\n[{year}] Searching SC judgments (court_type='3')...")

    try:
        page_num = 0
        async for page in client.search_all(
            search_q,
            page_size=PAGE_SIZE,
            court_type=COURT_TYPE,
        ):
            page_num += 1
            items = [judgment_to_dict(j) for j in page.items]
            if not items:
                break

            out_path = year_dir / f"page_{page_num:04d}.json"
            if not out_path.exists():
                with open(out_path, "w", encoding="utf-8") as f:
                    json.dump({
                        "year":       year,
                        "page":       page_num,
                        "total":      page.total_count,
                        "items":      items,
                        "fetched_at": datetime.utcnow().isoformat() + "Z",
                    }, f, ensure_ascii=False, indent=2)
                saved += len(items)
                print(f"  [{year}] Page {page_num} — {len(items)} judgments "
                      f"(total reported: {page.total_count})")
            else:
                print(f"  [{year}] Page {page_num} already exists, skipping.")

    except Exception as e:
        print(f"  [ERROR] Year {year}: {type(e).__name__}: {e}", file=sys.stderr)

    print(f"  [{year}] Done — {saved} new records saved.")
    return saved


async def main():
    setup_dirs()

    try:
        from bharat_courts.judgments.client import JudgmentSearchClient
    except ImportError:
        print("ERROR: bharat-courts not installed. Run: pip install bharat-courts")
        sys.exit(1)

    print("=" * 62)
    print("  AJSU-Core — SC Judgment Downloader (bharat-courts live)")
    print(f"  Court     : Supreme Court of India (court_type=3)")
    print(f"  Years     : {list(YEARS)}")
    print(f"  Output    : {BASE_DIR.resolve()}")
    print("=" * 62)
    print("\n  Note: Portal uses CAPTCHA — solved automatically via OCR.")
    print("  If repeated CAPTCHA failures occur, run:")
    print("    pip install 'bharat-courts[ocr]'\n")

    total = 0
    async with JudgmentSearchClient() as client:
        for year in YEARS:
            count = await fetch_year(client, year)
            total += count

    print(f"\n✅ Complete — {total} judgment records across {len(list(YEARS))} years.")

    # Write manifest
    manifest = {
        "source":            "bharat-courts (live portal)",
        "portal":            "judgments.ecourts.gov.in",
        "court_type":        COURT_TYPE,
        "court":             "Supreme Court of India",
        "years":             list(YEARS),
        "total_downloaded":  total,
        "timestamp":         datetime.utcnow().isoformat() + "Z",
    }
    manifest_path = BASE_DIR / "manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"📄 Manifest → {manifest_path}")


if __name__ == "__main__":
    asyncio.run(main())
