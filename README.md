# polytypst

`polytypst` turns scanned academic and technical PDFs into typeset **Typst** (`.typ` / `.pdf`) and **LaTeX** (`.tex`) editions, with OCR transcript stores, figure extraction, native counter numbering, scan parity checks, and automated edition audits.

## Quick Start

```bash
uv sync
uv run polytypst --help
```

### Common Commands

```bash
# Transcribe a scan PDF or image folder, then build
uv run polytypst path/to/scan.pdf --backend gemini

# List catalog books and build / audit / check scan parity
uv run polytypst books
uv run polytypst build <book-key>
uv run polytypst audit <book-key>
uv run polytypst parity <book-key> --edition <edition>
uv run polytypst rules
```

## Development Checks

```bash
uv run ruff check src tests scripts
uv run pytest -q
```

Book state (`$POLYTYPST_BOOKS`), build outputs (`$POLYTYPST_OUTPUT`), and fonts/assets (`$POLYTYPST_ASSETS`) live outside the repository.
