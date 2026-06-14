"""Generate 项目报告.pdf from 项目报告.md.

Uses reportlab. We don't try to replicate every markdown feature — we parse the
subset our report actually uses: H1-H4, paragraphs, lists, tables, code blocks,
images, blockquotes.
"""
from __future__ import annotations

import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)


ROOT = Path(__file__).resolve().parent
SRC = ROOT / "项目报告.md"
OUT = ROOT / "项目报告.pdf"
SCREENSHOTS_DIR = ROOT / "screenshots"
DIAGRAMS_DIR = ROOT / "diagrams"


# Windows Chinese font.
FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
if Path(FONT_REG).exists():
    pdfmetrics.registerFont(TTFont("YaHei", FONT_REG))
    pdfmetrics.registerFont(TTFont("YaHeiBold", FONT_BOLD))
    FONT = "YaHei"
    FONT_B = "YaHeiBold"
else:
    FONT = "Helvetica"
    FONT_B = "Helvetica-Bold"


# ---------- Styles ----------
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontName=FONT_B,
                    fontSize=22, leading=28, spaceAfter=14, textColor=colors.HexColor("#0B5FFF"))
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontName=FONT_B,
                    fontSize=16, leading=22, spaceBefore=14, spaceAfter=8,
                    textColor=colors.HexColor("#102A43"))
H3 = ParagraphStyle("H3", parent=ss["Heading3"], fontName=FONT_B,
                    fontSize=13, leading=18, spaceBefore=10, spaceAfter=6,
                    textColor=colors.HexColor("#102A43"))
H4 = ParagraphStyle("H4", parent=ss["Heading4"], fontName=FONT_B,
                    fontSize=11, leading=15, spaceBefore=8, spaceAfter=4,
                    textColor=colors.HexColor("#486581"))
BODY = ParagraphStyle("Body", parent=ss["BodyText"], fontName=FONT,
                      fontSize=10.5, leading=16, spaceAfter=6)
QUOTE = ParagraphStyle("Quote", parent=BODY, leftIndent=14,
                       textColor=colors.HexColor("#486581"),
                       fontSize=10, leading=15)
LIST_ITEM = ParagraphStyle("ListItem", parent=BODY, leftIndent=14,
                            bulletIndent=2)
CODE = ParagraphStyle("Code", parent=BODY, fontName="Courier",
                      fontSize=9, leading=12, leftIndent=10,
                      backColor=colors.HexColor("#F4F7FB"),
                      borderColor=colors.HexColor("#D9E2EC"),
                      borderWidth=0.5, borderPadding=4)


# ---------- Markdown → flowables ----------
def md_inline(text: str) -> str:
    """Convert markdown inline (**bold**, *italic*, `code`, links) to RML."""
    # Strip emoji that ReportLab can't render reliably — keep meaning by adding text.
    # Actually we keep them; YaHei has reasonable coverage.
    text = re.sub(r"\*\*(.+?)\*\*", r'<b>\1</b>', text)
    text = re.sub(r"`([^`]+)`", r'<font name="Courier" color="#0B5FFF">\1</font>', text)
    text = re.sub(r"\[(.+?)\]\(([^)]+)\)", r'\1', text)
    return text


def parse_table(lines: list[str], start: int) -> tuple[Table, int]:
    """Read a markdown table starting at lines[start]. Returns (Table, next_idx)."""
    headers = [c.strip() for c in lines[start].strip("|").split("|")]
    # Skip the divider row.
    idx = start + 2
    rows = []
    while idx < len(lines) and lines[idx].strip().startswith("|"):
        cells = [md_inline(c.strip()) for c in lines[idx].strip("|").split("|")]
        rows.append(cells)
        idx += 1
    # Build Paragraph cells so wrapping works.
    cell_style = ParagraphStyle("Cell", parent=BODY, fontSize=9, leading=12, spaceAfter=0)
    header_style = ParagraphStyle("Hdr", parent=cell_style, fontName=FONT_B,
                                   textColor=colors.white)
    data = [[Paragraph(h, header_style) for h in headers]]
    for r in rows:
        # pad missing cells
        while len(r) < len(headers):
            r.append("")
        data.append([Paragraph(c, cell_style) for c in r[:len(headers)]])
    n_col = len(headers)
    # Equal column widths, fitting page (A4 width ≈ 17 cm usable).
    col_w = [17.0 / n_col * cm] * n_col
    t = Table(data, colWidths=col_w, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B5FFF")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), FONT_B),
        ("FONTNAME", (0, 1), (-1, -1), FONT),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        ("TOPPADDING", (0, 0), (-1, 0), 6),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F4F7FB")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#FFFFFF"),
                                                colors.HexColor("#F4F7FB")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9E2EC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t, idx


def md_to_flowables(md_text: str) -> list:
    lines = md_text.splitlines()
    flow = []
    i = 0
    in_code = False
    code_buf = []
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # code fence
        if stripped.startswith("```"):
            if in_code:
                flow.append(Paragraph(("<br/>".join(code_buf) or "&nbsp;")
                                       .replace("&", "&amp;").replace("<", "&lt;")
                                       .replace("&lt;br/&gt;", "<br/>"), CODE))
                flow.append(Spacer(1, 6))
                code_buf = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_buf.append(line.replace("&", "&amp;").replace("<", "&lt;").replace(" ", "&nbsp;"))
            i += 1
            continue

        # blank
        if not stripped:
            i += 1
            continue

        # horizontal rule
        if stripped == "---":
            i += 1
            continue

        # headers
        if stripped.startswith("# "):
            flow.append(Paragraph(md_inline(stripped[2:]), H1))
            i += 1
            continue
        if stripped.startswith("## "):
            flow.append(Paragraph(md_inline(stripped[3:]), H2))
            i += 1
            continue
        if stripped.startswith("### "):
            flow.append(Paragraph(md_inline(stripped[4:]), H3))
            i += 1
            continue
        if stripped.startswith("#### "):
            flow.append(Paragraph(md_inline(stripped[5:]), H4))
            i += 1
            continue

        # blockquote
        if stripped.startswith(">"):
            flow.append(Paragraph(md_inline(stripped.lstrip("> ").strip()), QUOTE))
            i += 1
            continue

        # table (markdown pipe table)
        if stripped.startswith("|") and i + 1 < len(lines) and "---" in lines[i + 1]:
            t, i = parse_table(lines, i)
            flow.append(t)
            flow.append(Spacer(1, 6))
            continue

        # ordered/unordered list — collapse multi-line items by gathering until blank
        if re.match(r"^\s*([-*]|\d+\.)\s+", line):
            marker_re = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")
            while i < len(lines):
                cur = lines[i]
                if not cur.strip():
                    break
                m = marker_re.match(cur)
                if not m:
                    break
                indent, marker, content = m.groups()
                bullet = "•" if marker in ("-", "*") else marker
                flow.append(Paragraph(f"{bullet} &nbsp;{md_inline(content)}", LIST_ITEM))
                i += 1
            continue

        # ordinary paragraph (collapse until blank)
        para = []
        while i < len(lines):
            cur = lines[i]
            if not cur.strip():
                break
            if cur.lstrip().startswith(("#", ">", "|", "-", "*", "```")):
                break
            para.append(cur.strip())
            i += 1
        if para:
            flow.append(Paragraph(md_inline(" ".join(para)), BODY))
        else:
            # guard against infinite loop on unrecognized line
            i += 1

    return flow


def main() -> None:
    md_text = SRC.read_text(encoding="utf-8")
    flow = md_to_flowables(md_text)

    # Append diagrams + screenshots as an "Appendix · Figures" section.
    flow.append(PageBreak())
    flow.append(Paragraph("附录 · 配图清单", H2))
    figures = [
        (DIAGRAMS_DIR / "architecture.png", "图 A1 — 系统架构"),
        (DIAGRAMS_DIR / "ai_collaboration.png", "图 A2 — AI 协作时间线"),
        (SCREENSHOTS_DIR / "01_overview_bubble.png", "图 1 — 全球数字贸易格局（四象限气泡）"),
        (SCREENSHOTS_DIR / "02_overview_treemap.png", "图 2 — 商业服务出口规模（Treemap）"),
        (SCREENSHOTS_DIR / "03_wb_china_vs_benchmark.png", "图 3 — 中国 vs G20 ICT 服务出口占比"),
        (SCREENSHOTS_DIR / "04_wb_ranking.png", "图 4 — G20 互联网用户占比排名"),
        (SCREENSHOTS_DIR / "05_comtrade_sankey.png", "图 5 — 中国跨境电商品类出口流向"),
        (SCREENSHOTS_DIR / "06_customs_area.png", "图 6 — 中国月度进出口与差额"),
    ]
    for path, caption in figures:
        if path.exists():
            flow.append(Image(str(path), width=16 * cm, height=9 * cm, kind="proportional"))
            flow.append(Paragraph(caption, ParagraphStyle(
                "Caption", parent=BODY, alignment=TA_CENTER,
                fontSize=9, textColor=colors.HexColor("#486581"),
                spaceAfter=14)))

    doc = SimpleDocTemplate(
        str(OUT), pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title="数字贸易动态仪表盘 · 项目报告",
        author="任锂帅",
    )
    doc.build(flow)
    print(f"saved {OUT}  ({OUT.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
