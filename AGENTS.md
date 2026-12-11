# polytypst

- CLI: `uv run polytypst --help`
- Checks: `uv run ruff check src tests scripts` and `uv run pytest -q`
- LaTeX: `tectonic -X compile --keep-logs FILE.tex` (do not run `xelatex`, `tlmgr`, or `latexmk`)
- State: `$POLYTYPST_BOOKS`, `$POLYTYPST_OUTPUT`, and `$POLYTYPST_ASSETS` live outside this repo.
