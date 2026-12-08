"""Export Product_Blueprint.md to PDF. Markdown remains authoritative."""
from __future__ import annotations

import html
import re
from pathlib import Path

from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, Preformatted, SimpleDocTemplate, Spacer

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "docs" / "Product_Blueprint.md"
OUT = ROOT / "docs" / "Product_Blueprint.pdf"


def inline_fmt(s: str) -> str:
    s = html.escape(s)
    s = re.sub(r"`([^`]+)`", r"<font face='Courier'>\1</font>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", s)
    return s


def main() -> None:
    text = SRC.read_text(encoding="utf-8")
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="H1Custom", parent=styles["Heading1"], fontSize=16, spaceAfter=10, spaceBefore=14
        )
    )
    styles.add(
        ParagraphStyle(
            name="H2Custom", parent=styles["Heading2"], fontSize=13, spaceAfter=8, spaceBefore=12
        )
    )
    styles.add(
        ParagraphStyle(
            name="H3Custom", parent=styles["Heading3"], fontSize=11, spaceAfter=6, spaceBefore=10
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyCustom", parent=styles["BodyText"], fontSize=9, leading=12, spaceAfter=6
        )
    )
    styles.add(
        ParagraphStyle(name="CodeCustom", parent=styles["Code"], fontSize=8, leading=10, spaceAfter=6)
    )
    styles.add(
        ParagraphStyle(
            name="BulletCustom",
            parent=styles["BodyText"],
            fontSize=9,
            leading=12,
            leftIndent=18,
            spaceAfter=3,
        )
    )

    doc = SimpleDocTemplate(
        str(OUT),
        pagesize=LETTER,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title="AutoResolve AI — Product Blueprint",
        author="AutoResolve AI",
    )

    story: list = []
    in_code = False
    code_lines: list[str] = []

    def flush_code() -> None:
        nonlocal in_code, code_lines
        if code_lines:
            story.append(Preformatted("\n".join(code_lines), styles["CodeCustom"]))
            code_lines = []
        in_code = False

    for raw in text.splitlines():
        line = raw.rstrip("\n")
        if line.startswith("```"):
            if in_code:
                flush_code()
            else:
                in_code = True
                code_lines = []
            continue
        if in_code:
            code_lines.append(line)
            continue
        if not line.strip():
            story.append(Spacer(1, 4))
            continue
        if line.startswith("# "):
            story.append(Paragraph(inline_fmt(line[2:]), styles["H1Custom"]))
        elif line.startswith("## "):
            story.append(Paragraph(inline_fmt(line[3:]), styles["H2Custom"]))
        elif line.startswith("### "):
            story.append(Paragraph(inline_fmt(line[4:]), styles["H3Custom"]))
        elif line.startswith("> "):
            story.append(Paragraph(inline_fmt(line[2:]), styles["BodyCustom"]))
        elif line.startswith("- "):
            story.append(Paragraph("• " + inline_fmt(line[2:]), styles["BulletCustom"]))
        elif re.match(r"^\d+\.\s", line):
            story.append(Paragraph(inline_fmt(line), styles["BulletCustom"]))
        elif line.startswith("|"):
            story.append(Preformatted(line, styles["CodeCustom"]))
        elif set(line.strip()) <= set("-| :"):
            continue
        else:
            story.append(Paragraph(inline_fmt(line), styles["BodyCustom"]))

    flush_code()
    doc.build(story)
    print(f"Wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
