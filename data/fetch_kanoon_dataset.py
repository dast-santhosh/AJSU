"""
fetch_kanoon_dataset.py
-----------------------
Downloads the KanoonGPT Indian Case Laws dataset from HuggingFace
(Sumitedu/indian-case-laws, Apache-2.0) and saves a filtered subset
containing only Supreme Court records to data/kanoon/.

Dataset fields (key ones):
    id, case_title, court_name, court_code, decision_date,
    decision_year, citation_year, indexable_text, headnote_text,
    presiding_judge, coram_members, disposition_text,
    party_petitioner, party_respondent, neutral_citation

Usage:
    python data/fetch_kanoon_dataset.py

Requirements:
    pip install datasets huggingface_hub
"""

import json
import sys
from pathlib import Path
from datetime import datetime

# ── Config ────────────────────────────────────────────────────────────────────
DATASET_ID   = "Sumitedu/indian-case-laws"
OUTPUT_DIR   = Path(__file__).parent / "kanoon"
SC_CODES     = {"SC", "SUPCRT", "SUPREMECOURT"}   # known court_code values for SC
YEAR_MIN     = 1950   # dataset spans 1950–2026; keep all for now
YEAR_MAX     = 2026
CACHE_DIR    = OUTPUT_DIR / ".hf_cache"


def load_dataset_safe():
    try:
        from datasets import load_dataset
        return load_dataset
    except ImportError:
        print("ERROR: datasets not installed. Run: pip install datasets")
        sys.exit(1)


def is_sc_record(row: dict) -> bool:
    """Return True if the record is a Supreme Court judgment."""
    court_code = (row.get("court_code") or "").upper().strip()
    court_name = (row.get("court_name") or "").upper()
    return (
        court_code in SC_CODES
        or "SUPREME COURT" in court_name
        or "SUPCRT" in court_code
    )


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    load_dataset = load_dataset_safe()

    print("=" * 60)
    print("  AJSU-Core — KanoonGPT Dataset Downloader")
    print(f"  Dataset : {DATASET_ID}")
    print(f"  License : Apache-2.0")
    print(f"  Output  : {OUTPUT_DIR.resolve()}")
    print("=" * 60)

    print("\n⏳ Loading dataset from HuggingFace (streaming mode)...")
    ds = load_dataset(
        DATASET_ID,
        split="train",
        streaming=True,          # stream so we don't load 100M+ records into RAM
        cache_dir=str(CACHE_DIR),
        trust_remote_code=False,
    )

    # ── Output files ──────────────────────────────────────────────────────────
    all_out   = OUTPUT_DIR / "all_cases.jsonl"
    sc_out    = OUTPUT_DIR / "sc_cases.jsonl"

    total     = 0
    sc_count  = 0

    print(f"📂 Writing all cases  → {all_out}")
    print(f"📂 Writing SC cases   → {sc_out}\n")

    with open(all_out, "w", encoding="utf-8") as fall, \
         open(sc_out,  "w", encoding="utf-8") as fsc:

        for row in ds:
            total += 1
            fall.write(json.dumps(row, ensure_ascii=False) + "\n")

            if is_sc_record(row):
                sc_count += 1
                fsc.write(json.dumps(row, ensure_ascii=False) + "\n")

            if total % 10_000 == 0:
                print(f"  Processed {total:,} records — {sc_count:,} SC records so far...")

    print(f"\n✅ Done!")
    print(f"   Total records   : {total:,}")
    print(f"   SC records      : {sc_count:,}")

    # Write manifest
    manifest = {
        "source": DATASET_ID,
        "license": "Apache-2.0",
        "total_records": total,
        "sc_records": sc_count,
        "year_range": [YEAR_MIN, YEAR_MAX],
        "files": {
            "all": str(all_out.name),
            "sc_only": str(sc_out.name),
        },
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }
    manifest_path = OUTPUT_DIR / "manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"📄 Manifest → {manifest_path}")


if __name__ == "__main__":
    main()
