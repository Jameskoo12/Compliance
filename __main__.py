"""Shared docx styling helpers — strict monochrome engineering-report look.

All three documents share one visual language: black text with a small set of
grays, thin rules under sub-headings, heavier rules under section/week headings,
and right-aligned metadata via a right tab stop. Everything lives here so the
three builders stay short and consistent.
"""
from docx import Document
from docx.shared import Pt, RGBColor, Twips
from docx.enum.text import WD_TAB_ALIGNMENT, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

FONT = "Aptos"


def new_document():
    """A Document whose Normal style has no built-in paragraph spacing.

    python-docx's default Normal style adds 8pt after every paragraph and 1.15
    line spacing. We drive all spacing explicitly, so we zero the defaults here;
    otherwise the documents render looser than intended and overflow their pages.
    """
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(8.5)
    pf = normal.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing_rule = WD_LINE_SPACING.SINGLE
    return doc

# Gray palette (hex, no leading #). Anything outside this set would read as an accent.
BLACK = "000000"
DK = "404040"
MD = "595959"
LT = "808080"
RULE_GRAY = "BFBFBF"

# US Letter in twips (1440 twips = 1 inch)
PAGE_W = 12240
PAGE_H = 15840


def set_page(section, top, bottom, left, right):
    """Set US-Letter page size and margins (all values in twips)."""
    section.page_width = Twips(PAGE_W)
    section.page_height = Twips(PAGE_H)
    section.top_margin = Twips(top)
    section.bottom_margin = Twips(bottom)
    section.left_margin = Twips(left)
    section.right_margin = Twips(right)


def usable_width(section):
    return PAGE_W - section.left_margin.twips - section.right_margin.twips


def add_run(paragraph, text, *, size, bold=False, italic=False, color=None):
    """Add a text run in the report font. `size` is in points."""
    run = paragraph.add_run(text)
    run.font.name = FONT
    # Ensure the east-asian/complex-script slots use the same font so Word doesn't substitute.
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(attr), FONT)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    return run


def _border(paragraph, edge, size, color):
    pPr = paragraph._p.get_or_add_pPr()
    pbdr = pPr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        pPr.append(pbdr)
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(size))
    el.set(qn("w:space"), "1")
    el.set(qn("w:color"), color)
    pbdr.append(el)


def rule_below(paragraph, heavy=False):
    """Thin gray rule (sub-heading) or heavier black rule (section/week heading)."""
    _border(paragraph, "bottom", 8 if heavy else 4, BLACK if heavy else RULE_GRAY)


def rule_above(paragraph):
    _border(paragraph, "top", 4, RULE_GRAY)


def spacing(paragraph, before=None, after=None):
    pf = paragraph.paragraph_format
    if before is not None:
        pf.space_before = Twips(before)
    if after is not None:
        pf.space_after = Twips(after)
    return paragraph


def right_tab(paragraph, section):
    """Add a right-aligned tab stop at the right margin so '\\t' pushes text right."""
    paragraph.paragraph_format.tab_stops.add_tab_stop(
        Twips(usable_width(section)), WD_TAB_ALIGNMENT.RIGHT
    )
    return paragraph


def escalation(value):
    """First escalation name plus '+N' when several are listed."""
    if not value:
        return "—"
    parts = [p.strip() for p in str(value).split(";") if p.strip()]
    if not parts:
        return "—"
    return parts[0] + (f"  +{len(parts) - 1}" if len(parts) > 1 else "")
