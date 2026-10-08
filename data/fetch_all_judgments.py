"""
fetch_all_judgments.py
----------------------
Maximum-coverage Indian judgment downloader using bharat-courts[archive].

Sources:
  • AWS Open Data S3 archive (no CAPTCHA, real decision_date filtering)
  • Supreme Court of India : 1950 – present
  • All 25 High Courts      : 2010 – present

Output layout:
  data/judgments/
    sci/   <year>/  batch_<N>.jsonl
    hc/    <court_code>/ <year>/ batch_<N>.jsonl
    _progress.json          ← resume checkpoint (skip completed court+year combos)
    _manifest.json          ← final summary

Requirements:
    pip install "bharat-courts[archive]"

Usage:
    python data/fetch_all_judgments.py [--dry-run] [--court sci] [--year 2020]

    --dry-run   : print counts only, don't write files
    --court X   : only process this court code (e.g. sci, madras, delhi)
    --year N    : only process this year
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

# ── Configuration ─────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).parent / "judgments"
BATCH_SIZE  = 500          # rows per JSONL batch file
SC_YEAR_MIN = 1950
HC_YEAR_MIN = 2010
YEAR_MAX    = datetime.utcnow().year

# All 25 HC codes as registered in bharat_courts.courts — exact strings
ALL_HC_CODES = [
    "allahabad", "andhra", "bombay", "calcutta", "chhattisgarh",
    "delhi", "gauhati", "gujarat", "himachal", "jammu",
    "jharkhand", "karnataka", "kerala", "madras", "manipur",
    "meghalaya", "mp", "orissa", "patna", "punjab",
    "rajasthan", "sikkim", "telangana", "tripura", "uttarakhand",
]

PROGRESS_FILE = BASE_DIR / "_progress.json"
MANIFEST_FILE = BASE_DIR / "_manifest.json"


# ── Helpers ───────────────────────────────────────────────────────────────────

def judgment_to_dict(j) -> dict:
    """Serialise a Judgment model to a plain dict."""
    return {
        "cnr":                  j.cnr,
        "title":                j.title,
        "court":                j.court.code if j.court else None,
        "court_name_raw":       j.court_name_raw,
        "judges":               list(j.judges) if j.judges else [],
        "decision_date":        j.decision_date.isoformat() if j.decision_date else None,
        "date_of_registration": j.date_of_registration.isoformat() if j.date_of_registration else None,
        "citation":             j.citation,
        "disposal_nature":      j.disposal_nature,
        "pdf_path":             j.pdf_path,
        "year":                 j.year,
        "source":               j.source,
    }


def load_progress() -> dict:
    if PROGRESS_FILE.exists():
        return json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
    return {}


def save_progress(progress: dict):
    PROGRESS_FILE.write_text(json.dumps(progress, indent=2), encoding="utf-8")


def progress_key(court_code: str, year: int) -> str:
    return f"{court_code}:{year}"


def out_dir(court_code: str, year: int) -> Path:
    if court_code == "sci":
        d = BASE_DIR / "sci" / str(year)
    else:
        d = BASE_DIR / "hc" / court_code / str(year)
    d.mkdir(parents=True, exist_ok=True)
    return d


# ── Core download loop ────────────────────────────────────────────────────────

async def fetch_court_year(
    client,
    court_code: str,
    year: int,
    *,
    dry_run: bool = False,
) -> int:
    """Stream all judgments for one court+year. Returns count written."""
    directory = out_dir(court_code, year)
    batch_num = 0
    total     = 0
    buffer    = []

    async for j in client.iter_judgments(
        court=court_code,
        year=year,
        batch_size=BATCH_SIZE,
    ):
        buffer.append(judgment_to_dict(j))
        total += 1

        if len(buffer) >= BATCH_SIZE:
            batch_num += 1
            if not dry_run:
                path = directory / f"batch_{batch_num:04d}.jsonl"
                with open(path, "w", encoding="utf-8") as f:
                    for row in buffer:
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
            buffer.clear()
            print(f"    [{court_code}/{year}] {total:,} records...", flush=True)

    # flush remainder
    if buffer:
        batch_num += 1
        if not dry_run:
            path = directory / f"batch_{batch_num:04d}.jsonl"
            with open(path, "w", encoding="utf-8") as f:
                for row in buffer:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")

    return total


async def get_count(client, court_code: str, year: int) -> int:
    """Return archive row count for a court+year without fetching full data."""
    try:
        counts = await client.count(court=court_code, year=year)
        return sum(counts.values())
    except Exception:
        return -1


# ── Main ──────────────────────────────────────────────────────────────────────

async def main(args: argparse.Namespace):
    BASE_DIR.mkdir(parents=True, exist_ok=True)

    try:
        from bharat_courts.archive.client import ArchiveClient
    except ImportError:
        print("ERROR: bharat-courts[archive] not installed.")
        print("  Run: pip install 'bharat-courts[archive]'")
        sys.exit(1)

    progress  = load_progress()
    grand_total = 0
    summary   = {}

    # Build work list
    if args.court:
        courts = [args.court]
    else:
        courts = ["sci"] + ALL_HC_CODES

    print("=" * 66)
    print("  AJSU-Core — Maximum Indian Judgment Downloader")
    print(f"  Source  : AWS Open Data archive (bharat-courts[archive])")
    print(f"  Courts  : {len(courts)}  (SC + 25 HCs)")
    print(f"  SC years: {SC_YEAR_MIN}–{YEAR_MAX}")
    print(f"  HC years: {HC_YEAR_MIN}–{YEAR_MAX}")
    print(f"  Output  : {BASE_DIR.resolve()}")
    if args.dry_run:
        print("  MODE    : DRY RUN (counts only, no files written)")
    print("=" * 66)

    async with ArchiveClient() as client:
        for court_code in courts:
            year_min = SC_YEAR_MIN if court_code == "sci" else HC_YEAR_MIN
            years    = range(year_min, YEAR_MAX + 1)
            if args.year:
                years = [args.year]

            court_total = 0
            print(f"\n▶ {court_code.upper()} ({year_min}–{YEAR_MAX})")

            for year in years:
                key = progress_key(court_code, year)
                if key in progress and not args.dry_run:
                    n = progress[key]
                    print(f"  ✓ {year} — already done ({n:,} records), skipping.")
                    court_total += n
                    grand_total += n
                    continue

                try:
                    if args.dry_run:
                        n = await get_count(client, court_code, year)
                        print(f"  {year} — ~{n:,} records (dry run)")
                    else:
                        print(f"  {year} — downloading...", end=" ", flush=True)
                        n = await fetch_court_year(
                            client, court_code, year, dry_run=False
                        )
                        progress[key] = n
                        save_progress(progress)
                        print(f"✓ {n:,} records")

                    court_total += n
                    grand_total += n

                except Exception as e:
                    print(f"  [ERROR] {court_code}/{year}: {type(e).__name__}: {e}",
                          file=sys.stderr)

            summary[court_code] = court_total
            print(f"  → {court_code} total: {court_total:,}")

    # Write manifest
    manifest = {
        "source":        "bharat-courts[archive] / AWS Open Data",
        "courts":        courts,
        "sc_year_range": [SC_YEAR_MIN, YEAR_MAX],
        "hc_year_range": [HC_YEAR_MIN, YEAR_MAX],
        "total_records": grand_total,
        "per_court":     summary,
        "dry_run":       args.dry_run,
        "timestamp":     datetime.utcnow().isoformat() + "Z",
    }
    if not args.dry_run:
        MANIFEST_FILE.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print("\n" + "=" * 66)
    print(f"  COMPLETE — {grand_total:,} total records")
    if not args.dry_run:
        print(f"  Manifest → {MANIFEST_FILE}")
    print("=" * 66)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Maximum Indian judgment downloader")
    p.add_argument("--dry-run", action="store_true",
                   help="Print counts only, don't write files")
    p.add_argument("--court", default=None,
                   help="Only process this court code (e.g. sci, madras)")
    p.add_argument("--year", type=int, default=None,
                   help="Only process this year")
    return p.parse_args()


if __name__ == "__main__":
    asyncio.run(main(parse_args()))
