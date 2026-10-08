"""
fetch_sc_judgments.py
---------------------
Downloads Supreme Court judgments (2020–2024) using the bharat-courts package.
Saves raw JSON + metadata into data/sc_judgments/<year>/.

Usage:
    python data/fetch_sc_judgments.py

Requirements:
    pip install bharat-courts
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from datetime import datetime

from tqdm import tqdm

# ── Output directory ──────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent / "sc_judgments"
YEARS = range(2020, 2025)          # 2020, 2021, 2022, 2023, 2024
COURT = "SC"                        # Supreme Court of India


def setup_dirs():
    for year in YEARS:
        (BASE_DIR / str(year)).mkdir(parents=True, exist_ok=True)


async def fetch_year(client, year: int):
    """Fetch all SC judgments for a given year and save to disk."""
    year_dir = BASE_DIR / str(year)
    saved = 0
    skipped = 0

    print(f"\n[{year}] Fetching SC judgments...")

    try:
        # bharat-courts API: async generator over judgments
        async for judgment in client.iter_judgments(court=COURT, year=year):
            j_id = judgment.get("id") or judgment.get("doc_id") or f"unknown_{saved}"
            out_path = year_dir / f"{j_id}.json"

            if out_path.exists():
                skipped += 1
                continue

            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(judgment, f, ensure_ascii=False, indent=2)

            saved += 1

            if saved % 100 == 0:
                print(f"  [{year}] {saved} saved, {skipped} skipped...")

    except Exception as e:
        print(f"  [ERROR] Year {year}: {e}", file=sys.stderr)

    print(f"  [{year}] Done — {saved} new judgments saved, {skipped} already existed.")
    return saved


async def main():
    setup_dirs()

    # Import here so error is clear if package not installed
    try:
        from bharat_courts import CourtsClient
    except ImportError:
        print("ERROR: bharat-courts not installed. Run: pip install bharat-courts")
        sys.exit(1)

    print("=" * 60)
    print("  AJSU-Core — SC Judgment Downloader")
    print(f"  Court : Supreme Court of India")
    print(f"  Years : {list(YEARS)}")
    print(f"  Output: {BASE_DIR.resolve()}")
    print("=" * 60)

    total = 0
    async with CourtsClient() as client:
        for year in YEARS:
            count = await fetch_year(client, year)
            total += count

    print(f"\n✅ Complete — {total} judgments downloaded across {len(list(YEARS))} years.")

    # Write a simple manifest
    manifest = {
        "source": "bharat-courts",
        "court": COURT,
        "years": list(YEARS),
        "total_downloaded": total,
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }
    manifest_path = BASE_DIR / "manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"📄 Manifest written → {manifest_path}")


if __name__ == "__main__":
    asyncio.run(main())
