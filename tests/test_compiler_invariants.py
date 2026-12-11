"""Executable compiler, Typst compilation, and doc-hygiene invariants derived from ablation eval findings."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from polytypst.compiler.monograph import FigureLayout, MonographCompiler, MonographSpec
from polytypst.compiler.page_cleaner import PageCleaner
from polytypst.compiler.source_numbers import (
    LATEX,
    TYPST,
    TYPST_EQUATION_LAYOUT,
    TYPST_RULES,
    number_chapter,
)
from polytypst.compiler.typst_math import compile_typst
from polytypst.page_check import agents as pc_agents
from polytypst.page_check import check as pc_check
from polytypst.page_check import render as pc_render
from polytypst.page_check import verify as pc_verify
from polytypst.paths import REPO
from polytypst.repo_lint import (
    broken_markdown_links,
    dangling_doc_references,
    home_directory_paths,
    negative_typst_counter_updates,
)


def test_remaining_markdown_has_no_broken_links_or_home_paths() -> None:
    md_files = [p.relative_to(REPO).as_posix() for p in sorted(REPO.glob("*.md"))]
    assert broken_markdown_links(REPO) == []
    assert home_directory_paths(REPO, tuple(md_files)) == []


def test_no_dangling_doc_or_skill_references_in_code_or_root_docs() -> None:
    assert dangling_doc_references(REPO) == []
    for mod in (pc_check, pc_render, pc_verify):
        assert mod.RUNBOOK.strip()
        assert not mod.RUNBOOK.startswith("docs/")


def test_omp_dispatches_inline_runbook_prompt_without_at_prefix(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen: list[list[str]] = []

    def fake_run(cmd: list[str], **_kwargs: object) -> SimpleNamespace:
        seen.append(cmd)
        return SimpleNamespace(returncode=0)

    monkeypatch.delenv(pc_agents.NO_NESTED_ENV, raising=False)
    monkeypatch.setattr(pc_agents.subprocess, "run", fake_run)
    log = tmp_path / "run.log"
    assert pc_agents.omp("Inline instructions.", "Run BOOK=demo.", "demo-model", log) == 0
    assert seen == [["omp", "-p", "--no-session", "--model", "demo-model", "Inline instructions.\n\nRun BOOK=demo."]]


@settings(max_examples=40, deadline=None)
@given(
    chapter=st.integers(min_value=0, max_value=12),
    sec=st.integers(min_value=1, max_value=6),
    eq_n=st.integers(min_value=0, max_value=12),
)
def test_source_numbers_never_emits_negative_typst_counter_updates(
    chapter: int, sec: int, eq_n: int
) -> None:
    doc = f"== {sec} Heading\n\n$ x = {eq_n} $ <eq-{sec}-{eq_n}>\n\n$ y = {eq_n} $ <eq-{eq_n}>\n"
    out, _ = number_chapter(doc, chapter=chapter, writer=TYPST)
    assert negative_typst_counter_updates(out) == []


def test_source_numbers_zero_tag_and_section_wise_compile_in_typst(tmp_path: Path) -> None:
    src = "== 1 Intro\n\n$ x = 0 $ <eq-1-0>\n\n== 2 Next\n\n$ y = 1 $ <eq-2-1>\n"
    out, _ = number_chapter(src, chapter=1, writer=TYPST)
    assert negative_typst_counter_updates(out) == []
    typ = tmp_path / "eq.typ"
    pdf = tmp_path / "eq.pdf"
    typ.write_text(
        f"#let fit-display(body, ..args) = body\n{TYPST_RULES}\n{TYPST_EQUATION_LAYOUT}\n= Chapter 1\n{out}\n",
        encoding="utf-8",
    )
    compile_typst(typ, pdf)
    assert pdf.exists() and pdf.stat().st_size > 0

    tex_out, tex_resyncs = number_chapter(
        "## 1 Intro\n\n$$\nx = 1\n$$ <eq-1-1>\n",
        chapter=1,
        writer=LATEX,
    )
    assert tex_resyncs == []
    assert r"\label{eq-c1-1-1}" in tex_out


@settings(max_examples=30, deadline=None)
@given(
    source_org=st.sampled_from(["日本银行", "总务省统计局", "厚生劳动省", "IMF"]),
    body_sentence=st.sampled_from(
        ["这是正文第一段，说明图中的长期趋势。", "以下分析生产率变化的主要原因。", "从上述数据可以看出显著差异。"]
    ),
)
def test_page_cleaner_unpunctuated_source_never_swallows_following_prose(
    source_org: str, body_sentence: str
) -> None:
    spec = MonographSpec(
        slug="inv_fig",
        title="Inv",
        author="Author",
        domain="economics",
        lang="zh",
        figures=FigureLayout(caption_format="图 {chapter}-{number}", note_before_caption=True),
    )
    cleaner = PageCleaner.for_spec(spec)
    md = f"图 1-1 示例图\n\n资料来源：{source_org}\n\n{body_sentence}\n"
    cleaned = cleaner.clean(md, 10)
    assert body_sentence in cleaned.body
    assert body_sentence not in cleaner.figure_notes.get("1_1", "")


def test_monograph_figure_notes_with_multiline_markup_compile_in_typst(tmp_path: Path) -> None:
    spec = MonographSpec(
        slug="inv_typ",
        title="Inv",
        author="Author",
        domain="economics",
        lang="zh",
        figures=FigureLayout(caption_format="图 {chapter}-{number}", note_before_caption=True, pair_figures=False),
    )
    fig_dir = tmp_path / "figures"
    fig_dir.mkdir()
    (fig_dir / "fig_1_1.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"></svg>', encoding="utf-8")
    compiler = MonographCompiler(spec)
    compiler.cleaner.figure_notes["1_1"] = "注：包含 *斜体说明* 与 [方括号] 的图注。"
    raw = compiler.render_figure_group([("1_1", "图 1-1 测试图")], fig_dir)
    body = compiler.format_typst(raw)
    typ = tmp_path / "fig.typ"
    pdf = tmp_path / "fig.pdf"
    preamble = '#let fig-note(body) = block(text(size: 8.5pt, body))\n'
    typ.write_text(f"{preamble}{body}\n", encoding="utf-8")
    compile_typst(typ, pdf)
    assert pdf.exists() and pdf.stat().st_size > 0
