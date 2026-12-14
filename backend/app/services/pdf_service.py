"""Builds the downloadable project brief PDF with ReportLab.

All user/AI text is XML-escaped before it is handed to ReportLab's Paragraph markup parser,
so text such as "<b>" or "&" in a project request can never inject markup or break rendering.
"""
from __future__ import annotations

import logging
import os
import re
from datetime import datetime, timezone
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.config import get_settings
from app.schemas.response import ProjectAnalysis

logger = logging.getLogger("briefready.pdf")

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_FONT_CACHE: dict[str, tuple[str, str]] = {}

_FONT_CANDIDATES = [
    # Windows
    (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\arialbd.ttf"),
    (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuib.ttf"),
    # Linux
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
    # macOS
    ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
]


def _fonts() -> tuple[str, str]:
    """Use a Unicode TrueType font when available (curly quotes, accents, ₹ ...); else Helvetica."""
    if "fonts" in _FONT_CACHE:
        return _FONT_CACHE["fonts"]
    candidates = list(_FONT_CANDIDATES)
    custom = get_settings().pdf_font_path
    if custom:
        candidates.insert(0, (custom, custom))
    result = ("Helvetica", "Helvetica-Bold")
    for regular, bold in candidates:
        if os.path.isfile(regular):
            try:
                pdfmetrics.registerFont(TTFont("BR-Regular", regular))
                pdfmetrics.registerFont(TTFont("BR-Bold", bold if os.path.isfile(bold) else regular))
                result = ("BR-Regular", "BR-Bold")
                break
            except Exception as exc:  # noqa: BLE001 - fall back to the built-in font
                logger.warning("Could not load font %s: %s", regular, exc)
    _FONT_CACHE["fonts"] = result
    return result


def _t(value: object) -> str:
    """Escape any text for safe use inside a ReportLab Paragraph."""
    text = _CONTROL.sub("", "" if value is None else str(value))
    return escape(text).replace("\n", "<br/>")


def build_checklist(a: ProjectAnalysis) -> list[str]:
    items: list[str] = []
    for c in a.conflicts:
        items.append(f"Resolve conflict: {c.title}")
    for r in a.requirements:
        if r.status == "unclear":
            items.append(f"Clarify: {r.title}")
    for field in a.missingFields:
        items.append(f"Obtain from client: {field}")
    high = [q for q in a.questions if q.priority == "high"]
    if high:
        items.append(f"Get answers to all {len(high)} high-priority client question(s)")
    items.append("Confirm the final scope and deliverables with the client in writing")
    items.append("Agree the definition of done and acceptance criteria")
    items.append("Client signs off this brief before development starts")
    return items


def generate_brief_pdf(a: ProjectAnalysis) -> bytes:
    regular, bold = _fonts()
    base = getSampleStyleSheet()
    ink = colors.HexColor("#111827")
    muted = colors.HexColor("#4b5563")
    accent = colors.HexColor("#4f46e5")
    styles = {
        "title": ParagraphStyle("t", parent=base["Title"], fontName=bold, fontSize=22, leading=27,
                                textColor=ink, alignment=TA_LEFT, spaceAfter=2),
        "meta": ParagraphStyle("m", parent=base["Normal"], fontName=regular, fontSize=9, textColor=muted,
                               spaceAfter=10),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName=bold, fontSize=13.5, leading=17,
                             textColor=accent, spaceBefore=12, spaceAfter=5),
        "body": ParagraphStyle("b", parent=base["Normal"], fontName=regular, fontSize=10, leading=14,
                               textColor=ink, spaceAfter=4),
        "small": ParagraphStyle("s", parent=base["Normal"], fontName=regular, fontSize=9, leading=12.5,
                                textColor=muted, spaceAfter=6),
        "quote": ParagraphStyle("q", parent=base["Normal"], fontName=regular, fontSize=10, leading=14,
                                textColor=ink, leftIndent=8, borderPadding=(6, 6, 6, 8),
                                backColor=colors.HexColor("#f3f4f6"), spaceAfter=8),
        "cell": ParagraphStyle("c", parent=base["Normal"], fontName=regular, fontSize=9, leading=12, textColor=ink),
        "cellb": ParagraphStyle("cb", parent=base["Normal"], fontName=bold, fontSize=9, leading=12, textColor=ink),
    }

    def P(text: str, style: str = "body") -> Paragraph:
        return Paragraph(text, styles[style])

    story: list = [
        P(_t(a.projectName), "title"),
        P(_t(f"Project brief generated by BriefReady on "
             f"{datetime.now(timezone.utc).strftime('%d %b %Y, %H:%M UTC')}"), "meta"),
        P("Original request", "h2"),
        P(_t(a.originalRequest), "quote"),
    ]

    def requirement_section(title: str, status: str, empty: str) -> None:
        items = [r for r in a.requirements if r.status == status]
        story.append(P(_t(f"{title} ({len(items)})"), "h2"))
        if not items:
            story.append(P(_t(empty), "small"))
            return
        for r in items:
            lines = [f"<font name='{bold}'>{_t(r.title)}</font>  <font color='#6b7280'>[{_t(r.category)}]</font>",
                     _t(r.description)]
            block = [P("<br/>".join(lines))]
            if r.evidence:
                block.append(P(f"Evidence: \u201c{_t(r.evidence)}\u201d", "small"))
            story.append(KeepTogether(block))

    requirement_section("Confirmed requirements", "confirmed", "No requirements were explicitly confirmed.")
    requirement_section("Unclear requirements", "unclear", "No unclear requirements were found.")
    requirement_section("Missing requirements", "missing", "No missing requirements were found.")

    if a.missingFields:
        story.append(P("Information still needed", "h2"))
        story.append(P(_t(", ".join(a.missingFields))))

    story.append(P(_t(f"Conflicts ({len(a.conflicts)})"), "h2"))
    if a.conflicts:
        rows = [[P("Conflict", "cellb"), P("Statement 1", "cellb"), P("Statement 2", "cellb"), P("Explanation", "cellb")]]
        for c in a.conflicts:
            rows.append([P(_t(c.title), "cell"), P(_t(f"\u201c{c.statement1}\u201d"), "cell"),
                         P(_t(f"\u201c{c.statement2}\u201d"), "cell"), P(_t(c.explanation), "cell")])
        table = Table(rows, colWidths=[32 * mm, 40 * mm, 40 * mm, 62 * mm], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2ff")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(table)
    else:
        story.append(P("No conflicting requirements were detected.", "small"))

    story.append(P(_t(f"Client clarification questions ({len(a.questions)})"), "h2"))
    if a.questions:
        for i, q in enumerate(a.questions, 1):
            tag = {"high": "#b91c1c", "medium": "#b45309", "low": "#047857"}[q.priority]
            story.append(P(f"{i}. {_t(q.question)}  <font color='{tag}'>({q.priority.upper()})</font>"))
    else:
        story.append(P("No questions generated.", "small"))

    story.append(P("Project checklist", "h2"))
    for item in build_checklist(a):
        story.append(P(f"[&nbsp;&nbsp;]&nbsp;&nbsp;{_t(item)}"))

    buf = BytesIO()

    def footer(canvas, doc) -> None:
        canvas.saveState()
        canvas.setFont(regular, 8)
        canvas.setFillColor(muted)
        canvas.drawString(18 * mm, 10 * mm, "BriefReady \u2013 AI-generated analysis; verify with the client before work starts.")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm,
                            bottomMargin=18 * mm, title=a.projectName[:200], author="BriefReady",
                            subject="Project brief")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
