"""Lightweight CLI argument helpers kept free of heavy PDF/image/ML imports."""

import argparse
from pathlib import Path

from .paths import BUILD_ENV, set_build_root


def parse_pages(text: str) -> set[int]:
    """'31-34,40' -> {31, 32, 33, 34, 40}."""
    pages: set[int] = set()
    for part in text.split(","):
        first, _, last = part.strip().partition("-")
        try:
            start, stop = int(first), int(last or first)
        except ValueError:
            raise argparse.ArgumentTypeError(
                f"pages must look like 3,7-9, got {text!r}"
            ) from None
        if start < 1 or stop < start:
            raise argparse.ArgumentTypeError(
                f"pages count from 1 and a range runs low to high, got {part.strip()!r}"
            )
        pages.update(range(start, stop + 1))
    return pages


def build_dir_option() -> argparse.ArgumentParser:
    """A parent parser with `--build-dir`, which sets $POLYTYPST_BUILD for the rest of the run."""
    option = argparse.ArgumentParser(add_help=False)
    option.add_argument(
        "--build-dir",
        type=Path,
        metavar="DIR",
        help=f"write and read each book's .md, .typ and .tex in DIR/<book>/ (default: ${BUILD_ENV}, "
        "else build/ beside the PDF); the PDF stays in the book's output folder",
    )
    return option


def apply_build_dir(option: argparse.ArgumentParser, argv: list[str]) -> None:
    found, _ = option.parse_known_args(argv)
    if found.build_dir:
        set_build_root(found.build_dir)
