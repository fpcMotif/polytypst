"""Executable static hygiene checks replacing unstructured agent prose and traits.

Each function returns a sorted list of `path:line: reason` strings; empty means clean.
"""

import ast
import re
from pathlib import Path

from .paths import REPO

BANNED_LATEX_BINS = frozenset({"xelatex", "tlmgr", "latexmk"})
MARKDOWN_PAGES_ALLOWLIST = frozenset({"src/book_state.py", "src/compiler/monograph.py"})
BOOK_STATE_TOKENS = ("transcripts", "book_state", "source_ocr", "markdown_pages")
DESTRUCTIVE_CALLS = (".unlink", ".rmtree", "os.remove", "shutil.rmtree")
LOG_FUNCTIONS = ("print", "log", "warning", "error", "exception")
HOME_PATH_RE = re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+/")
MD_LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)#]+)(?:#[^)]*)?\)")


def banned_latex_invocations(root: Path = REPO) -> list[str]:
    """Subprocess/command string literals invoking xelatex, tlmgr, or latexmk in src/, scripts/, tests/."""
    hits: list[str] = []
    for folder in ("src", "scripts", "tests"):
        base = root / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.py")):
            if path.relative_to(root).as_posix() in {"src/repo_lint.py", "tests/test_code_hygiene.py"}:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Constant)
                    and isinstance(node.value, str)
                    and node.value in BANNED_LATEX_BINS
                ):
                    rel = path.relative_to(root).as_posix()
                    hits.append(f"{rel}:{node.lineno}: banned LaTeX command {node.value!r}; use tectonic")
    return sorted(hits)


def direct_markdown_pages_joins(root: Path = REPO) -> list[str]:
    """Direct `"markdown_pages"` literals outside `src/book_state.py` and `src/compiler/monograph.py`."""
    hits: list[str] = []
    for folder in ("src", "scripts"):
        base = root / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.py")):
            rel = path.relative_to(root).as_posix()
            if rel in MARKDOWN_PAGES_ALLOWLIST or rel == "src/repo_lint.py":
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and node.value == "markdown_pages":
                    hits.append(f"{rel}:{node.lineno}: use Book.transcripts / book_state.transcripts() instead of 'markdown_pages'")
    return sorted(hits)


def destructive_book_state_calls(root: Path = REPO) -> list[str]:
    """Destructive unlink/rmtree/remove calls targeting book transcript or source_ocr state paths."""
    hits: list[str] = []
    for folder in ("src", "scripts"):
        base = root / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.py")):
            rel = path.relative_to(root).as_posix()
            if rel == "src/repo_lint.py":
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                fn = ast.unparse(node.func)
                if not any(fn.endswith(suffix) for suffix in DESTRUCTIVE_CALLS):
                    continue
                call_src = ast.unparse(node)
                if any(token in call_src for token in BOOK_STATE_TOKENS):
                    hits.append(f"{rel}:{node.lineno}: destructive call on book state: {call_src}")
    return sorted(hits)


def log_and_reraise_handlers(root: Path = REPO) -> list[str]:
    """`except` blocks in src/ that only log/print and bare-`raise` without adding context."""
    hits: list[str] = []
    src = root / "src"
    if not src.is_dir():
        return hits
    for path in sorted(src.rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not (isinstance(node, ast.ExceptHandler) and len(node.body) == 2):
                continue
            first, second = node.body
            if (
                isinstance(second, ast.Raise)
                and second.exc is None
                and isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Call)
            ):
                fn = ast.unparse(first.value.func)
                if any(tok in fn for tok in LOG_FUNCTIONS):
                    hits.append(f"{rel}:{node.lineno}: log-and-reraise handler")
    return sorted(hits)


def home_directory_paths(root: Path = REPO, folders: tuple[str, ...] = ("src", "scripts", "books", "tests")) -> list[str]:
    """Hardcoded `/Users/<name>/` or `/home/<name>/` paths in checked source or markdown files."""
    hits: list[str] = []
    for folder in folders:
        target = root / folder
        paths = [target] if target.is_file() else sorted(target.rglob("*")) if target.is_dir() else []
        for path in paths:
            if not path.is_file() or path.suffix.lower() not in {".py", ".toml", ".md", ".ts", ".sh"}:
                continue
            rel = path.relative_to(root).as_posix()
            if rel in {"src/repo_lint.py", "tests/test_code_hygiene.py", "tests/test_books.py"}:
                continue
            for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if HOME_PATH_RE.search(line):
                    hits.append(f"{rel}:{n}: hardcoded home directory path")
    return sorted(hits)


def broken_markdown_links(root: Path = REPO, paths: list[Path] | None = None) -> list[str]:
    """Broken relative local file links in markdown files."""
    hits: list[str] = []
    if paths is None:
        paths = [
            p
            for p in sorted(root.rglob("*.md"))
            if not any(part in {".git", ".venv", "node_modules", "target"} for part in p.parts)
        ]
    for path in paths:
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for match in MD_LINK_RE.finditer(line):
                target = match.group(1).strip()
                if not target or target.startswith(("http://", "https://", "mailto:", "file://")):
                    continue
                resolved = (path.parent / target).resolve()
                if not resolved.exists():
                    hits.append(f"{rel}:{n}: broken link {target!r}")
    return sorted(hits)


DOC_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_/-])(?:docs/[A-Za-z0-9_./-]+\.md|\.(?:claude|agents|agent)/skills/[A-Za-z0-9_./-]+)"
)
NEG_TYPST_COUNTER_RE = re.compile(r"counter\([^)]+\)\.update\(-\d+\)")


def dangling_doc_references(root: Path = REPO, folders: tuple[str, ...] = ("src", "scripts")) -> list[str]:
    """References to deleted docs/*.md or .claude/.agents/.agent skills paths in source/scripts/markdown."""
    hits: list[str] = []
    targets: list[Path] = [p for p in sorted(root.glob("*.md")) if p.is_file()]
    for folder in folders:
        base = root / folder
        if base.is_dir():
            targets.extend(sorted(base.rglob("*.py")))
    for path in targets:
        rel = path.relative_to(root).as_posix()
        if rel == "src/repo_lint.py":
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for match in DOC_PATH_RE.finditer(line):
                ref = match.group(0).rstrip("/")
                if not (root / ref).exists():
                    hits.append(f"{rel}:{n}: dangling doc/skill path {ref!r}")
    return sorted(hits)


def negative_typst_counter_updates(typst_source: str) -> list[str]:
    """Negative Typst counter updates (e.g. `counter(math.equation).update(-1)`), which fail in Typst."""
    return [m.group(0) for m in NEG_TYPST_COUNTER_RE.finditer(typst_source)]

