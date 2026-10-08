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
