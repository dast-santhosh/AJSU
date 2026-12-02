# ajsu-core

Core engine for the AJSU project.

## Structure

```
ajsu-core/
├── ajsu-env/       # Virtual environment (never commit this)
├── data/           # Raw input data (documents, PDFs, CSVs)
├── parser/         # Document parsers (PDF, OCR, HTML, structured data)
├── engine/         # Core reasoning / processing engine
├── tests/          # Unit and integration tests
├── output/         # Generated results, exports, reports
├── requirements.txt
└── README.md
```

## Setup

```bash
# Activate the virtual environment
# Windows:
.\ajsu-env\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Git Workflow

- Commit after every working milestone
- Branch naming: `feature/<name>`, `fix/<name>`
- Never push `ajsu-env/` or `output/` to remote

## CLI Usage

The statutory knowledge engine CLI is accessible via `ajsu.py`:

```bash
# 1. Lookup a section by number and offense commission date
python ajsu.py lookup --section "IPC 302" --date "2022-03-15"
# Returns active IPC 302 text + "Note: BNS 103 applies to offenses post July 1 2024"

# 2. Translate an old statutory section to its new equivalent provision
python ajsu.py translate --from "IPC 420"
# Returns BNS 318 equivalent section number + canonical text + mapping type (MERGED)

# 3. Discover all related sections connected via statutory relationships
python ajsu.py related --section "BNS 103" --depth 2
# Returns all 15 connected provisions (BNS 101, BNS 34, BSA 108, etc.) with relationship types

# 4. Search statutory provisions related to a crime by keyword
python ajsu.py search --keyword "theft"
# Searches titles, notes, and descriptions, returning all matching laws with short titles

# 5. Validate a legal citation from a document against offense commission date
python ajsu.py validate --cite "Section 302 IPC" --date "2025-01-10"
# Flags as WRONG REGIME and suggests active provision BNS 103

# 6. Benchmark section lookup latency (Target: < 50ms)
python ajsu.py benchmark --sample 100
# Measures min, mean, median, p95, p99 latencies across random provisions and verifies SLA compliance (< 50ms)
```

## Pre-Commit Testing Suite

Run the comprehensive pre-commit test suite before every commit:

```bash
# Run pre-commit test suite (76 test cases)
python -m pytest tests/test_precommit_suite.py -v

# Run full project test suite (167 test cases)
python -m pytest tests/
```

Test coverage includes:
1. **Correct Routing**: Substantive (`IPC` <-> `BNS`), Procedural (`CrPC` <-> `BNSS`), and Evidentiary (`IEA` <-> `BSA`) transitions.
2. **Wrong Regime Detection**: Automatic rejection and active suggestions for post-cutoff legacy citations and pre-cutoff new citations under Article 20(1).
3. **REPEALED / MODIFIED Flags**: Full verification for modified or omitted sections (`IPC 377`, `CrPC 154`, `IPC 124A`, `IPC 303`, `IPC 497`).
4. **Zero-Hallucination Gate**: Strict rejections of non-existent provisions with zero synthesized text.
5. **Cross-Reference Traversal**: Graph traversal at depths 1 and 2 discovering substantive definitions, defences (`BNS 34`), and evidentiary rules (`BSA 108`, `BSA 26`, `BSA 23`).
6. **Edge Dates & Boundaries**: Precision boundary testing (`2024-06-30` 23:59 vs `2024-07-01` 00:00, leap years, ISO timestamps).
7. **Performance Benchmark SLA**: Guarantees all lookups execute in strictly under 50ms (achieved median ~1.4ms via composite SQLite B-tree indexes).

