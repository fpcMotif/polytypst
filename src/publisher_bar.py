"""Typed publisher bar rules for rebuilt books.

Replaces runtime scraping of `docs/prompts/math-book-check.md` and `docs/publisher-bar.md`.
Rule 0: the book's own scan wins; where two rows differ, the first row wins.
"""

from dataclasses import dataclass
from typing import Literal

BarGroup = Literal["look", "publisher"]


@dataclass(frozen=True)
class BarRule:
    """One visual or structural acceptance rule shown to look-review checkers."""

    item: str
    pass_when: str
    group: BarGroup

    def markdown_row(self) -> str:
        return f"| {self.item} | {self.pass_when} |"


LOOK_BAR: tuple[BarRule, ...] = (
    BarRule(
        "Type profile",
        "The `type` field has no `!`. Latin text sets 45 to 80 characters per line, and CJK text 50 to 90 half-width units. The line pitch is 1.15 to 1.5 times the body size for Latin text, and 1.4 to 1.8 for CJK text.",
        "look",
    ),
    BarRule(
        "Hierarchy",
        "Chapter title, section heading, theorem head and body text each have one size and one weight. No heading looks like body text, and no body text looks like a heading.",
        "look",
    ),
    BarRule(
        "Chapter opening",
        'The title starts at the same height as in the other chapters. The title does not hyphenate, and no scan line such as a running head or "CHAPTER 2" prints under it.',
        "look",
    ),
    BarRule(
        "Math",
        "Every display is centred or set to the book's indent. No prose or command name sets as math letters, such as 𝑥𝑟𝑖𝑔ℎ𝑡𝑎𝑟𝑟𝑜𝑤 or 𝐸𝑎𝑐ℎ𝑜𝑓. No formula prints as raw text, such as `int_N K`. Equation numbers align at the right margin.",
        "look",
    ),
    BarRule(
        "Tables",
        "The header row is the scan's header, not its first data row. Rules are thin, and columns line up.",
        "look",
    ),
    BarRule(
        "Figures",
        "A figure is a vector drawing, sits inside the text block, and has its caption below it.",
        "look",
    ),
    BarRule(
        "Index",
        "Each entry starts on its own line, and subentries indent under it. No running head of the scan prints as a heading.",
        "look",
    ),
    BarRule(
        "Page",
        "Text fills the page to the foot, except at the end of a chapter. Running heads and page numbers sit at the same place on every page.",
        "look",
    ),
)

PUBLISHER_BAR: tuple[BarRule, ...] = (
    BarRule(
        "Page and text block proportions",
        "The text block is a tall rectangle. It is about 1.6 to 1.7 times as high as it is wide. The text block is centred on the page or offset as the scan offsets it.",
        "publisher",
    ),
    BarRule(
        "Margins",
        "Outer margin is wider than inner margin or equal to it. Foot margin is wider than head margin. No text, figure or table crosses the page edge. A wide figure or table may pass the text block by 5 mm at most.",
        "publisher",
    ),
    BarRule(
        "Body size and leading, Latin",
        "The `type` field has no `!`. The line pitch is 1.15 to 1.5 times the body size. Every page of the same kind uses one size and one pitch.",
        "publisher",
    ),
    BarRule(
        "Body size and leading, CJK",
        "Body text sets on a square grid. The line pitch is 1.4 to 1.8 times the body size. A paragraph starts with an indent of the width the scan uses.",
        "publisher",
    ),
    BarRule(
        "CJK line breaks",
        "No closing mark or pause mark starts a line. No opening mark ends a line.",
        "publisher",
    ),
    BarRule(
        "Widows and orphans",
        "No page starts with the last line of a paragraph. No page ends with the first line of a paragraph.",
        "publisher",
    ),
    BarRule(
        "Hyphenation limits",
        "No more than three consecutive lines end in a hyphen. No heading breaks at a hyphen. No chapter title breaks at a hyphen.",
        "publisher",
    ),
    BarRule(
        "Running heads and folios",
        "The running head and the folio sit at the same place on every page of a kind. A chapter-opening page has a folio and no running head. Even pages carry the chapter title. Odd pages carry the section title.",
        "publisher",
    ),
    BarRule(
        "Chapter openings",
        "Every chapter title starts at the same height. The title is bold and centred in the AMS style, or as the scan sets it. The number sits above the title. No running head prints on the page.",
        "publisher",
    ),
    BarRule(
        "Heading hierarchy",
        "Chapter, section, subsection and sub-subsection differ in size, weight or shape, and one level never looks like the next. Each level keeps one style on all pages.",
        "publisher",
    ),
    BarRule(
        "Theorem head",
        "Head and number sit on the line of the body text, followed by a period or a space of the scan's width. The style is the same for every theorem of one kind.",
        "publisher",
    ),
    BarRule(
        "Theorem body",
        "Theorems, lemmas and propositions set in the body style of the scan. Definitions and remarks set upright.",
        "publisher",
    ),
    BarRule(
        "Proof and QED mark",
        'A proof starts with an italic or small-capital "Proof". The QED mark is an empty square. It sits at the right edge of the last line, or on a line of its own if the last line is a display.',
        "publisher",
    ),
    BarRule(
        "Display math spacing",
        "A display has the same space above and below. The space is one line or less. A display never touches the line above or below. A display is centred or set at the book's indent.",
        "publisher",
    ),
    BarRule(
        "Equation numbers",
        "Numbers sit at the right margin. They use one form in the whole book. A number never overlaps the formula. A long formula moves the number to its own line.",
        "publisher",
    ),
    BarRule(
        "Table rules",
        "A table has a top rule, a header rule and a bottom rule. It has no vertical rules and no other horizontal rules. A table has a caption. Rules are thin.",
        "publisher",
    ),
    BarRule(
        "Figure quality",
        "A figure is a vector drawing or a clean raster. Lines are at least 0.5 pt at print size. Text in a figure is a sans serif face at 8 to 10 pt. Shading steps differ by 15 percent at least.",
        "publisher",
    ),
    BarRule(
        "Figure captions",
        "The caption sits below a figure and above a table. It has no end punctuation. Parts a, b, c are in bold. A figure under 78 mm wide may take a side caption.",
        "publisher",
    ),
    BarRule(
        "Index layout",
        "The index has two columns. Each entry starts on its own line. A subentry is indented under its entry. Page numbers follow the entry. The heading is set like a chapter title.",
        "publisher",
    ),
    BarRule(
        "Notation layout",
        "The list of symbols has one symbol per line. The symbol sits in the left column and its meaning in the right column. The list is in the front matter or at the back, as the scan places it.",
        "publisher",
    ),
    BarRule(
        "Front matter",
        "The order follows the scan (usually half-title, title, copyright, dedication, preface, contents; the order is unconfirmed). Pages before the main text use roman folios. The main text starts at arabic 1.",
        "publisher",
    ),
    BarRule(
        "Contents",
        "Each entry has a leader and a right-aligned page number. Subentries indent under their parent. Chapter entries have more space above them.",
        "publisher",
    ),
)

ALL_BAR_RULES: tuple[BarRule, ...] = (*LOOK_BAR, *PUBLISHER_BAR)


def bar_markdown_rows(rules: tuple[BarRule, ...] = ALL_BAR_RULES) -> list[str]:
    """Render typed bar rules as two-column `| Item | PASS when |` markdown rows."""
    return [rule.markdown_row() for rule in rules]
