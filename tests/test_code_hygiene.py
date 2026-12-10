"""Executable hygiene, schema, and invariant tests replacing unstructured agent prose."""

import json
import subprocess
import sys
from pathlib import Path

import pymupdf
import pytest

from polytypst.book_state import BookStateError, book_state
from polytypst.corrections import Cause, record, validate_quality_store
from polytypst.edition import Book
from polytypst.look_review import (
    PageEntry,
    audit_row_problems,
    cause_id_problems,
    format_report,
    group_problems,
    sample_gate_problems,
    spot_check_problems,
    write_groups,
)
from polytypst.page_check import PageCheck
from polytypst.page_check.agents import NO_NESTED_ENV, fatal_log_error, omp
from polytypst.page_check.render import render_grade_problems, validate_render_grades
from polytypst.page_check.verify import verdict_problems, verify_runbook
from polytypst.paths import REPO
from polytypst.publisher_bar import ALL_BAR_RULES, bar_markdown_rows
from polytypst.repo_lint import (
    banned_latex_invocations,
    destructive_book_state_calls,
    direct_markdown_pages_joins,
    home_directory_paths,
    log_and_reraise_handlers,
)
from polytypst.review import (
    FORMATS,
    finding_problems,
    latex_log_measures,
    measure_checks,
)

HEAVY_IMPORTS = ("pymupdf", "numpy", "PIL", "httpx", "matplotlib")


def test_cli_import_loads_no_heavy_dependencies() -> None:
    code = (
        "import json, sys, polytypst.cli; "
        f"print(json.dumps(sorted(set({list(HEAVY_IMPORTS)!r}) & set(sys.modules))))"
    )
    res = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert json.loads(res.stdout) == []


def test_no_banned_latex_binaries_in_code_or_tests() -> None:
    assert banned_latex_invocations(REPO) == []


def test_no_direct_markdown_pages_joins_outside_book_state() -> None:
    assert direct_markdown_pages_joins(REPO) == []


def test_no_destructive_calls_on_book_state_paths() -> None:
    assert destructive_book_state_calls(REPO) == []


def test_no_log_and_reraise_handlers_in_src() -> None:
    assert log_and_reraise_handlers(REPO) == []


def test_no_home_directory_paths_in_code_and_tests() -> None:
    assert home_directory_paths(REPO, ("src", "scripts", "books", "tests")) == []


def test_quality_store_jsonl_files_are_valid() -> None:
    assert validate_quality_store() == []


def test_book_state_refuses_pin_inside_repository(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POLYTYPST_BOOKS", str(REPO / "output"))
    with pytest.raises(BookStateError, match="outside the repository"):
        book_state(Path("probe"))


def test_finding_problems_rejects_unknown_format() -> None:
    row = {
        "id": "Bb-01",
        "book": "b",
        "severity": "P1",
        "format": "docx",
        "where": "p1",
        "what": "bad",
        "evidence": "e",
        "status": "open",
    }
    errs = finding_problems(row)
    assert any("format 'docx'" in e for e in errs)
    for fmt in FORMATS:
        assert finding_problems(row | {"format": fmt}) == []


def test_latex_log_measures_counts_control_sequences_math_shift_and_10pt_overfull() -> None:
    log = (
        "Overfull \\hbox (12.5pt too wide) in paragraph\n"
        "Overfull \\hbox (4.0pt too wide) in paragraph\n"
        "! Undefined control sequence.\n"
        "! Missing $ inserted.\n"
    )
    m = latex_log_measures(log)
    assert m["overfull_hbox_over_10pt"] == 1
    assert m["overfull_hbox_over_50pt"] == 0
    assert m["undefined_control_sequences"] == 1
    assert m["missing_math_shift"] == 1
    misses = measure_checks({"book.log": m})
    assert any("undefined_control_sequences" in x for x in misses)
    assert any("missing_math_shift" in x for x in misses)


def test_page_check_record_enforces_field_and_false_positive_invariants(tmp_path: Path) -> None:
    doc = pymupdf.open()
    doc.new_page(width=200, height=300).insert_text((20, 40), "page 1")
    scan = tmp_path / "scan.pdf"
    doc.save(scan)
    book = Book.adhoc(scan, out_dir=tmp_path / "out" / "probe")
    book.transcripts.mkdir(parents=True)
    (book.transcripts / "p_001.md").write_text("alpha beta gamma", encoding="utf-8")
    check = PageCheck("probe", book, root=tmp_path / "results", scan_override=scan)
    check.page_png(1).parent.mkdir(parents=True)
    check.page_png(1).write_bytes(b"png1")
    receipt = check.receipt(1)
    assert receipt is not None
    out = check.results.folder / "p1-1.jsonl"

    with pytest.raises(BookStateError, match="<= 40"):
        check.record(out, 1, receipt, [{"kind": "word", "transcript": "x" * 41, "scan": "y", "note": ""}])
    with pytest.raises(BookStateError, match="already present"):
        check.record(out, 1, receipt, [{"kind": "missing_text", "transcript": "", "scan": "beta", "note": ""}])
    with pytest.raises(BookStateError, match="meant: "):
        check.record(out, 1, receipt, [{"kind": "scan_typo", "transcript": "foo", "scan": "foo", "note": "typo"}])
    with pytest.raises(BookStateError, match="table N"):
        check.record(out, 1, receipt, [{"kind": "table_cell", "transcript": "1", "scan": "2", "note": "bad"}])
    with pytest.raises(BookStateError, match="scan prints this"):
        check.record(out, 1, receipt, [{"kind": "sum", "transcript": "10", "scan": "10", "note": "total"}])
    with pytest.raises(BookStateError, match="width/spacing-only"):
        check.record(out, 1, receipt, [{"kind": "mark", "transcript": "多大?", "scan": "多大？", "note": ""}])

    check.record(out, 1, receipt, [{"kind": "scan_typo", "transcript": "foo", "scan": "foo", "note": "meant: bar"}])
    assert out.exists()


def test_agents_detect_fatal_log_and_block_nested_runs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    log = tmp_path / "run.log"
    log.write_text("ok\nHTTP 429 RESOURCE_EXHAUSTED\n", encoding="utf-8")
    assert fatal_log_error(log) == "HTTP 429 RESOURCE_EXHAUSTED"

    monkeypatch.setenv(NO_NESTED_ENV, "1")
    nested_log = tmp_path / "nested.log"
    assert omp("runbook.md", "hi", "m", nested_log) == 2
    assert NO_NESTED_ENV in nested_log.read_text(encoding="utf-8")


def test_render_grade_and_verdict_schema_validators(tmp_path: Path) -> None:
    good = {"book": "b", "label": "Table1", "grade": "A", "content": [], "presentation": []}
    assert render_grade_problems(good, "b") == []
    assert any("grade 'D'" in e for e in render_grade_problems(good | {"grade": "D"}, "b"))
    path = tmp_path / "r1.jsonl"
    path.write_text(json.dumps(good) + "\n", encoding="utf-8")
    assert validate_render_grades(path, "b", ["Table1"]) == []
    assert any("missing labels Table2" in e for e in validate_render_grades(path, "b", ["Table1", "Table2"]))

    assert verdict_problems({"verdict": "scan_typo", "detail": ""}) != []
    assert verdict_problems({"verdict": "scan_typo", "detail": "meant X"}) == []
    assert "scan_typo" in verify_runbook()


def test_look_review_strict_audit_cause_id_spot_and_sample_gates(tmp_path: Path) -> None:
    entry = PageEntry(1, [1], "png/r_001.png", ["png/s_001.png"], 5.2, "overflow")
    bad_audit = {
        "page": 1,
        "scan_pages": [1],
        "overflow_pt": 5.2,
        "result": "PASS",
        "checks": {"looks": "PASS", "figures": "N/A", "numbering": "PASS", "content": "PASS", "overflow": "PASS"},
    }
    errs = audit_row_problems(bad_audit, entry)
    assert any("contradicts overflow_pt" in e for e in errs)

    qroot = tmp_path / "quality"
    record(Cause(id="RC-06", root_cause="statements", layer="code", status="fixed"), qroot)
    known = {"RC-06": Cause(id="RC-06", root_cause="statements", layer="code", status="fixed")}
    assert any("THM-SPACE" in e for e in cause_id_problems({"cause_id": "THM-SPACE", "severity": "P1"}, known))
    assert any("severity 'P0'" in e for e in cause_id_problems({"cause_id": "RC-06", "severity": "P2"}, known))
    assert cause_id_problems({"cause_id": "RC-06", "severity": "P0"}, known) == []

    review = tmp_path / "sample"
    review.mkdir()
    write_groups(review, [(1, 1)])
    (review / "group_01.jsonl").write_text(
        json.dumps(
            {
                "id": "TBD",
                "book": "b",
                "severity": "P2",
                "format": "typst",
                "where": "p1",
                "what": "w",
                "evidence": "e",
                "status": "open",
                "cause": "build",
                "cause_id": "RC-06",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    (review / "group_01.audit.jsonl").write_text(
        json.dumps(
            {
                "page": 1,
                "scan_pages": [1],
                "overflow_pt": 0.0,
                "result": "FAIL",
                "checks": {"looks": "FAIL", "figures": "N/A", "numbering": "PASS", "content": "PASS", "overflow": "PASS"},
            }
        )
        + "\n",
        encoding="utf-8",
    )
    assert any("severity 'P0'" in e for e in group_problems(review, 1, 1, 1, quality_root=qroot))

    (review / "spot_check.jsonl").write_text(
        "\n".join(
            json.dumps({"page": p, "item": f"i{p}", "agent_right": p <= 3, "why": "checked"})
            for p in range(1, 6)
        )
        + "\n",
        encoding="utf-8",
    )
    assert any("only 3/5 agent_right" in e for e in spot_check_problems(review))
    assert any("sample review not merged" in e for e in sample_gate_problems(review))
    assert "book: b" in format_report(review, "b")
    assert len(ALL_BAR_RULES) == 30 and len(bar_markdown_rows()) == 30


def test_audit_hits_resolves_unprefixed_source_rule_names(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from polytypst import books as books_module
    from polytypst import books_cli
    from polytypst.compiler.monograph import MonographSpec, build_source
    from polytypst.compiler.source_numbers import TYPST
    from polytypst.edition import Edition

    pdf = tmp_path / "x.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_text((72, 120), "Ordinary body prose with enough characters for a line.", fontsize=11)
    doc.save(pdf)
    typ = build_source(pdf, "typ")
    typ.parent.mkdir(parents=True)
    typ.write_text(TYPST.chapter_start + "#strong[定理 7] 设 $P$ 是域.\n", encoding="utf-8")
    spec = MonographSpec(domain="math", slug="x", title="X", author="A")
    book = Book(spec, tmp_path, {"monograph": Edition(pdf, lambda *_: None, spec=spec)})
    monkeypatch.setattr(books_cli, "books", lambda: {"probe": book})
    monkeypatch.setattr(books_module, "books", lambda: {"probe": book})
    baseline = tmp_path / "baseline.json"
    baseline.write_text("{}\n", encoding="utf-8")
    assert books_cli.main("audit", ["probe", "--baseline", str(baseline), "--hits", "LITERAL_ITEM_HEAD"]) == 1
    assert "hit: TYPST_LITERAL_ITEM_HEAD" in capsys.readouterr().out

