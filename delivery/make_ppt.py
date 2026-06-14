"""Generate 演示PPT.pptx via python-pptx.

Dual-line theme: 数据成果 + AI 协作过程.
Designed for 16:9 widescreen, classroom projection.
"""
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Cm, Inches, Pt


ROOT = Path(__file__).resolve().parent
SCREENSHOTS = ROOT / "screenshots"
DIAGRAMS = ROOT / "diagrams"
OUT = ROOT / "演示PPT.pptx"


# Brand palette.
BRAND = RGBColor(0x0B, 0x5F, 0xFF)
ACCENT = RGBColor(0x1F, 0xB6, 0xFF)
DARK = RGBColor(0x10, 0x2A, 0x43)
GRAY = RGBColor(0x48, 0x65, 0x81)
LIGHT_BG = RGBColor(0xF4, 0xF7, 0xFB)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ORANGE = RGBColor(0xFF, 0xB0, 0x00)
GREEN = RGBColor(0x0A, 0x7B, 0x34)
RED = RGBColor(0xB3, 0x26, 0x1E)

CN_FONT = "Microsoft YaHei"


# ---------- Build the presentation ----------
prs = Presentation()
prs.slide_width = Cm(33.867)   # 16:9
prs.slide_height = Cm(19.05)


# ---------- Helpers ----------
def blank_slide():
    layout = prs.slide_layouts[6]  # blank
    return prs.slides.add_slide(layout)


def add_rect(slide, x, y, w, h, fill, *, line=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
    return shape


def add_text(slide, x, y, w, h, text, *,
             size=18, color=DARK, bold=False, align=PP_ALIGN.LEFT,
             font=CN_FONT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Cm(0)
    tf.margin_right = Cm(0)
    tf.margin_top = Cm(0)
    tf.margin_bottom = Cm(0)
    p = tf.paragraphs[0]
    p.alignment = align
    if "\n" in text:
        lines = text.split("\n")
        run = p.add_run()
        run.text = lines[0]
        run.font.name = font
        run.font.size = Pt(size)
        run.font.color.rgb = color
        run.font.bold = bold
        for ln in lines[1:]:
            np = tf.add_paragraph()
            np.alignment = align
            r = np.add_run()
            r.text = ln
            r.font.name = font
            r.font.size = Pt(size)
            r.font.color.rgb = color
            r.font.bold = bold
    else:
        run = p.add_run()
        run.text = text
        run.font.name = font
        run.font.size = Pt(size)
        run.font.color.rgb = color
        run.font.bold = bold
    return tb


def add_image(slide, path, x, y, w=None, h=None):
    return slide.shapes.add_picture(str(path), x, y, width=w, height=h)


def add_footer(slide, page_num: int, total: int):
    add_text(slide, Cm(1), Cm(18.2), Cm(20), Cm(0.6),
             "数字贸易动态仪表盘 · Vibe Coding",
             size=9, color=GRAY)
    add_text(slide, Cm(28), Cm(18.2), Cm(5), Cm(0.6),
             f"{page_num} / {total}",
             size=9, color=GRAY, align=PP_ALIGN.RIGHT)


def title_bar(slide, title: str, subtitle: str | None = None, *,
              brand_color=BRAND):
    # Top color bar
    add_rect(slide, 0, 0, prs.slide_width, Cm(2.2), brand_color)
    add_text(slide, Cm(1), Cm(0.4), Cm(28), Cm(1.0),
             title, size=24, bold=True, color=WHITE)
    if subtitle:
        add_text(slide, Cm(1), Cm(1.3), Cm(28), Cm(0.7),
                 subtitle, size=11, color=WHITE)


# ===========================================================
# Slide construction
# ===========================================================
TOTAL = 22

# --- Slide 1: Cover ---
s = blank_slide()
add_rect(s, 0, 0, prs.slide_width, prs.slide_height, BRAND)
# Decorative bar
add_rect(s, 0, Cm(10), prs.slide_width, Cm(0.15), ACCENT)
add_text(s, Cm(2), Cm(5.5), Cm(30), Cm(1.5),
         "数字贸易动态仪表盘", size=42, bold=True, color=WHITE)
add_text(s, Cm(2), Cm(7.5), Cm(30), Cm(1),
         "跨境电商 × 数字服务贸易 · 5 大权威源 · 6 个 Tab · 9 类故事图",
         size=16, color=WHITE)
add_text(s, Cm(2), Cm(11), Cm(30), Cm(0.8),
         "Vibe Coding · 用 Claude Code 把项目从 0 建到 100",
         size=14, color=WHITE, bold=True)
add_text(s, Cm(2), Cm(16.8), Cm(30), Cm(0.6),
         "商业数据库 · 2026 · 任锂帅",
         size=11, color=WHITE)

# --- Slide 2: 议程 ---
s = blank_slide()
title_bar(s, "议程 · 今天分两条线讲", "数据成果 + AI 协作过程")
items = [
    ("一", "数据成果", "5 大数据源 / 4 张故事图 / 中国 vs G20 / 最新月度动态", BRAND),
    ("二", "AI 协作过程", "CLAUDE.md / Workflow / Bug 自愈 / 中文本地化", ORANGE),
    ("三", "局限与学到了什么", "Vibe Coding 的真实体感 · 人 / AI 分工", GREEN),
]
y = Cm(4)
for num, title, body, color in items:
    add_rect(s, Cm(2), y, Cm(2.5), Cm(2.5), color)
    add_text(s, Cm(2), y, Cm(2.5), Cm(2.5), num,
             size=36, bold=True, color=WHITE, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE)
    add_text(s, Cm(5.5), y + Cm(0.2), Cm(25), Cm(0.9),
             title, size=20, bold=True, color=DARK)
    add_text(s, Cm(5.5), y + Cm(1.2), Cm(25), Cm(1.2),
             body, size=12, color=GRAY)
    y += Cm(4)
add_footer(s, 2, TOTAL)

# --- Slide 3: 项目目标 (line 1 starts) ---
s = blank_slide()
title_bar(s, "一 · 数据成果", "自动整合 5 大权威源，让数据自己说话")
add_text(s, Cm(2), Cm(3.5), Cm(28), Cm(0.8),
         "项目目标", size=22, bold=True, color=BRAND)
goals = [
    "✓ 自动抓取 5 大权威数据源（WB / OECD Digital / OECD BATIS / Comtrade / 中国海关）",
    "✓ 单位本地化（亿 / 千亿 / 万亿美元），符合中文阅读习惯",
    "✓ 比较型自动洞察：rank · gap · 演变方向 · 来源",
    "✓ 6 类故事图：气泡四象限 / Treemap / 桑基 / 动画地图 / 对比折线 / 面积图",
    "✓ 方法论 Tab：每个数据源的口径、滞后期、不可比之处都摊在桌面上",
    "✓ 离线兜底：断网时用样本数据，UI 红色徽章明示「📦 示例数据」",
]
y = Cm(5.5)
for line in goals:
    add_text(s, Cm(2), y, Cm(30), Cm(0.9), line, size=13, color=DARK)
    y += Cm(1.3)
add_footer(s, 3, TOTAL)

# --- Slide 4: 数据源 ---
s = blank_slide()
title_bar(s, "5 大数据源 · 最新到哪一年", "数据滞后是源的限制，不是工具问题")
sources = [
    ("World Bank", "ICT 出口占比 / 服务贸易\n互联网用户占比", "2024", "G20 19 国"),
    ("OECD Digital", "DT1/DT2/DOT1/DOT2\n数字贸易实验性指标", "2023", "25 个欧洲经济体"),
    ("OECD BATIS", "服务贸易平衡口径", "2024", "OECD+伙伴"),
    ("UN Comtrade", "HS × 14 目的地", "2024", "中国出口"),
    ("中国海关", "月度进出口与差额", "2026-05 ⚡", "中国总量"),
]
# Header row
add_rect(s, Cm(2), Cm(3.8), Cm(30), Cm(1.0), BRAND)
headers = ["数据源", "内容", "最新到", "覆盖范围"]
xs = [Cm(2.3), Cm(8), Cm(20), Cm(24)]
ws = [Cm(5.5), Cm(11.5), Cm(3.5), Cm(8)]
for hx, hw, ht in zip(xs, ws, headers):
    add_text(s, hx, Cm(4), hw, Cm(0.8), ht,
             size=12, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
y = Cm(4.9)
for i, (name, content, year, cover) in enumerate(sources):
    bg = LIGHT_BG if i % 2 == 0 else WHITE
    add_rect(s, Cm(2), y, Cm(30), Cm(1.7), bg)
    add_text(s, xs[0], y + Cm(0.3), ws[0], Cm(1.1), name,
             size=12, bold=True, color=BRAND)
    add_text(s, xs[1], y + Cm(0.2), ws[1], Cm(1.3), content,
             size=10.5, color=DARK)
    add_text(s, xs[2], y + Cm(0.3), ws[2], Cm(1.1), year,
             size=12, bold=True,
             color=GREEN if "2026" in year else DARK)
    add_text(s, xs[3], y + Cm(0.3), ws[3], Cm(1.1), cover,
             size=11, color=GRAY)
    y += Cm(1.75)
add_footer(s, 4, TOTAL)

# --- Slide 5: KPI 4 cards ---
s = blank_slide()
title_bar(s, "一图看懂今日数字贸易 · 4 张 KPI 卡", "打开仪表盘的第一眼")
kpis = [
    ("🌐 中国互联网普及率", "92.0%", "+1.4 pp YoY", "G20 第 9/19", BRAND),
    ("🆕 OECD 数字服务出口占比", "24.4%", "领跑瑞典 44.1%", "2023 · OECD 均值 (n=25)", ACCENT),
    ("📦 跨境电商品类出口", "6,765 亿美元", "+0.9% YoY", "2024 · UN Comtrade", ORANGE),
    ("⚖️ 中国月度贸易差额", "+1,054 亿美元", "较去年同月 +27 亿", "2026-05 · 海关", GREEN),
]
col_w = Cm(7.5)
y = Cm(4.5)
for i, (label, value, delta, caption, color) in enumerate(kpis):
    x = Cm(1.5) + col_w * i + Cm(0.4) * i
    add_rect(s, x, y, col_w, Cm(6.5), WHITE, line=color)
    add_rect(s, x, y, col_w, Cm(0.4), color)
    add_text(s, x + Cm(0.3), y + Cm(0.8), col_w - Cm(0.6), Cm(1.0),
             label, size=12, color=GRAY)
    add_text(s, x + Cm(0.3), y + Cm(1.8), col_w - Cm(0.6), Cm(2.2),
             value, size=22, bold=True, color=DARK)
    add_text(s, x + Cm(0.3), y + Cm(4.2), col_w - Cm(0.6), Cm(1.0),
             delta, size=11, bold=True, color=color)
    add_text(s, x + Cm(0.3), y + Cm(5.3), col_w - Cm(0.6), Cm(1.0),
             caption, size=10, color=GRAY)
add_footer(s, 5, TOTAL)

# --- Slide 6: Bubble chart ---
s = blank_slide()
title_bar(s, "故事图一 · 数字基础设施 × 数字贸易表现 × 经济规模",
          "一张图回答 3 个问题 · 中国在右上象限")
add_image(s, SCREENSHOTS / "01_overview_bubble.png",
          Cm(1), Cm(3.0), w=Cm(24))
# Insight panel
add_rect(s, Cm(25.5), Cm(3.0), Cm(7.5), Cm(13.5), LIGHT_BG)
add_text(s, Cm(25.7), Cm(3.2), Cm(7.2), Cm(0.8),
         "📖 怎么读", size=12, bold=True, color=BRAND)
notes = [
    ("右上", "双高象限 — 中国在这里"),
    ("左上", "印度 — 高 ICT 占比但低普及"),
    ("右下", "高普及但 ICT 占比低（美/英/沙特）"),
    ("左下", "双低（墨西哥/日本/土耳其）"),
    ("", ""),
    ("发现", "中国是 G20 中唯一一个三维都强的大型经济体"),
]
y = Cm(4.2)
for k, v in notes:
    if k:
        add_text(s, Cm(25.7), y, Cm(1.5), Cm(0.7),
                 k, size=10, bold=True, color=BRAND)
        add_text(s, Cm(27.3), y, Cm(5.7), Cm(1.8),
                 v, size=10, color=DARK)
    y += Cm(1.7) if k == "发现" else Cm(1.5)
add_footer(s, 6, TOTAL)

# --- Slide 7: Treemap ---
s = blank_slide()
title_bar(s, "故事图二 · 全球数字服务出口的二八格局",
          "前 4 国占了 58%；中国第 5 · 3,840 亿美元 · 占 8.3%")
add_image(s, SCREENSHOTS / "02_overview_treemap.png",
          Cm(1), Cm(3.0), w=Cm(24))
add_rect(s, Cm(25.5), Cm(3.0), Cm(7.5), Cm(13.5), LIGHT_BG)
add_text(s, Cm(25.7), Cm(3.2), Cm(7.2), Cm(0.8),
         "📖 关键数字", size=12, bold=True, color=BRAND)
rank = [
    ("第 1", "🇺🇸 美国", "1.15 万亿美元", "25.0%"),
    ("第 2", "🇬🇧 英国", "6,476 亿美元", "14.0%"),
    ("第 3", "🇩🇪 德国", "4,701 亿美元", "10.2%"),
    ("第 4", "🇫🇷 法国", "4,026 亿美元", "8.7%"),
    ("第 5", "🇨🇳 中国", "3,840 亿美元", "8.3%"),
]
y = Cm(4.5)
for r, c, v, p in rank:
    add_text(s, Cm(25.7), y, Cm(1.5), Cm(0.7),
             r, size=11, bold=True, color=BRAND)
    add_text(s, Cm(27.2), y, Cm(2.8), Cm(0.7),
             c, size=11, color=DARK, bold=True)
    add_text(s, Cm(25.7), y + Cm(0.8), Cm(7.2), Cm(0.6),
             f"  {v}  ·  {p}", size=9.5, color=GRAY)
    y += Cm(1.8)
add_footer(s, 7, TOTAL)

# --- Slide 8: China vs benchmark ---
s = blank_slide()
title_bar(s, "故事图三 · 中国 vs G20 · 追赶还是领先",
          "ICT 服务出口占比 · 蓝粗线远超中位虚线")
add_image(s, SCREENSHOTS / "03_wb_china_vs_benchmark.png",
          Cm(1), Cm(3.0), w=Cm(22))
add_rect(s, Cm(23.5), Cm(3.0), Cm(9.5), Cm(13.5), LIGHT_BG)
add_text(s, Cm(23.7), Cm(3.2), Cm(9.2), Cm(0.8),
         "📖 自动洞察（仪表盘原文）", size=12, bold=True, color=BRAND)
insights = [
    "📌 中国 G20 第 2/19，值 16.94%",
    "    是 G20 中位（9.25%）的 1.83 倍",
    "",
    "📐 与美国差距 2019→2024",
    "    从领先 7.58 → 领先 9.06（领先扩大）",
    "",
    "🏆 G20 第一：印度 47.41%",
    "",
    "对比另一指标：互联网用户占比",
    "→ 中国 G20 第 9/19（中游）",
    "→ 与美国差距收窄 25.4 → 2.7 pp",
    "→ 典型的「追赶型增长」",
]
y = Cm(4.3)
for ln in insights:
    is_bold = ln.startswith(("📌", "📐", "🏆", "对比"))
    color = DARK if is_bold else GRAY
    add_text(s, Cm(23.7), y, Cm(9.2), Cm(0.7),
             ln, size=10, bold=is_bold, color=color)
    y += Cm(0.85)
add_footer(s, 8, TOTAL)

# --- Slide 9: Sankey ---
s = blank_slide()
title_bar(s, "故事图四 · 中国跨境电商品类出口流向",
          "2024 年 6,765 亿美元 → 8 大品类 → 4 大市场组")
add_image(s, SCREENSHOTS / "05_comtrade_sankey.png",
          Cm(1), Cm(3.0), w=Cm(22))
add_rect(s, Cm(23.5), Cm(3.0), Cm(9.5), Cm(13.5), LIGHT_BG)
add_text(s, Cm(23.7), Cm(3.2), Cm(9.2), Cm(0.8),
         "📖 数据要点", size=12, bold=True, color=BRAND)
sankey_notes = [
    ("第一品类", "电话机与通信设备 (HS 8517)"),
    ("规模", "2,148 亿美元 · 占 31.7%"),
    ("", ""),
    ("增长最快", "T 恤衫 +21.1% YoY"),
    ("下滑最快", "电子游戏设备 -34.7% YoY"),
    ("", ""),
    ("目的地", "美国 / 欧洲 / 东盟 / 日韩港"),
    ("结构变化", "东盟比例上升 · 与产业链外移一致"),
]
y = Cm(4.3)
for k, v in sankey_notes:
    if k:
        add_text(s, Cm(23.7), y, Cm(2.5), Cm(0.7),
                 k, size=10, bold=True, color=BRAND)
        add_text(s, Cm(26.3), y, Cm(6.6), Cm(0.7),
                 v, size=10, color=DARK)
    y += Cm(1.05)
add_footer(s, 9, TOTAL)

# --- Slide 10: Customs monthly area ---
s = blank_slide()
title_bar(s, "故事图五 · 中国月度进出口最新动态",
          "数据新鲜度：2026 年 5 月 · 仪表盘上最新一个月")
add_image(s, SCREENSHOTS / "06_customs_area.png",
          Cm(1), Cm(3.0), w=Cm(22))
add_rect(s, Cm(23.5), Cm(3.0), Cm(9.5), Cm(13.5), LIGHT_BG)
add_text(s, Cm(23.7), Cm(3.2), Cm(9.2), Cm(0.8),
         "📖 2026-05 数据", size=12, bold=True, color=BRAND)
customs_notes = [
    ("出口", "3,768 亿美元 · +19.4% YoY"),
    ("进口", "2,713 亿美元 · +27.5% YoY"),
    ("差额", "+1,054 亿美元"),
    ("", ""),
    ("滚动 12 月", "+1.17 万亿美元累计差额"),
    ("", ""),
    ("走势", "进口涨速 > 出口"),
    ("含义", "差额「绝对值大、走势收窄」"),
    ("", ""),
    ("18 年图像", "三次低点：2009 / 2015 / 2020"),
    ("→", "每次都快速反弹 · 中国贸易的韧性"),
]
y = Cm(4.3)
for k, v in customs_notes:
    if k:
        add_text(s, Cm(23.7), y, Cm(2.5), Cm(0.7),
                 k, size=10, bold=True, color=BRAND)
        add_text(s, Cm(26.3), y, Cm(6.6), Cm(0.7),
                 v, size=10, color=DARK)
    y += Cm(0.95)
add_footer(s, 10, TOTAL)

# --- Slide 11: Methodology highlight ---
s = blank_slide()
title_bar(s, "方法论 Tab · 数据分析的专业底线",
          "没有口径说明的数字 = 误导")
sections = [
    ("1", "实时数据源状态表",
     "🟢 实时 / 🗄️ 缓存 / ⚠️ 离线样本\n+ 缓存时间 + 行数 + 错误说明"),
    ("2", "G20 基线口径解释",
     "为什么 19 国（不含 EU）\n年度报告稳定的国家才进中位"),
    ("3", "每源完整 provenance",
     "agency · endpoint · 指标代码\n单位 · 滞后期 · 「怎么读」"),
    ("4", "跨源不可比清单 ⚠️",
     "BoP vs CIF/FOB vs HS 三种口径不能加总\nBATIS 平衡口径不能与原始 BoP 相加\nOECD DT/DOT 是实验性指标"),
    ("5", "引用模板",
     "可直接复制到论文 / 报告参考文献"),
]
cols = 3
col_w = Cm(10)
row_h = Cm(6.5)
for i, (num, title, body) in enumerate(sections):
    row, col = divmod(i, cols)
    x = Cm(1.2) + col_w * col + Cm(0.3) * col
    y = Cm(3.5) + row_h * row + Cm(0.3) * row
    add_rect(s, x, y, col_w, row_h, LIGHT_BG)
    add_rect(s, x, y, Cm(1.2), row_h, BRAND)
    add_text(s, x, y, Cm(1.2), row_h,
             num, size=24, bold=True, color=WHITE,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    add_text(s, x + Cm(1.5), y + Cm(0.4), col_w - Cm(1.8), Cm(1.2),
             title, size=13, bold=True, color=DARK)
    add_text(s, x + Cm(1.5), y + Cm(2.0), col_w - Cm(1.8), Cm(4),
             body, size=10, color=GRAY)
add_footer(s, 11, TOTAL)

# --- Slide 12: Line 2 starts — AI collaboration overview ---
s = blank_slide()
add_rect(s, 0, 0, prs.slide_width, prs.slide_height, ORANGE)
add_text(s, Cm(2), Cm(5), Cm(30), Cm(2), "二",
         size=120, bold=True, color=WHITE, align=PP_ALIGN.LEFT)
add_text(s, Cm(2), Cm(11), Cm(30), Cm(1.2),
         "AI 协作过程", size=42, bold=True, color=WHITE)
add_text(s, Cm(2), Cm(13.5), Cm(30), Cm(0.8),
         "10 个里程碑 · 2 个 Bug 自愈 · Workflow 多 agent · 用户全程不写代码",
         size=16, color=WHITE)

# --- Slide 13: AI collaboration timeline image ---
s = blank_slide()
title_bar(s, "AI 协作时间线 · 10 个里程碑",
          "从环境探查到方法论 Tab", brand_color=ORANGE)
add_image(s, DIAGRAMS / "ai_collaboration.png",
          Cm(1.5), Cm(3.0), w=Cm(30))
add_footer(s, 13, TOTAL)

# --- Slide 14: CLAUDE.md ---
s = blank_slide()
title_bar(s, "节点 1 · CLAUDE.md · 一切的起点",
          "在让 AI 写代码之前，先让我自己写清楚项目背景", brand_color=ORANGE)
add_text(s, Cm(2), Cm(3.3), Cm(30), Cm(0.8),
         "为什么 CLAUDE.md 比 prompt 工程更重要？",
         size=16, bold=True, color=DARK)
points = [
    ("• ", "一次写好背景，AI 永远不会忘", "每次对话 Claude Code 自动加载"),
    ("• ", "降低重复成本", "不用每次 prompt 里贴一遍数据源、技术栈"),
    ("• ", "强制你自己想清楚", "写不出来 = 没想清楚"),
    ("• ", "约束 AI 的「自由发挥」", "明确写「不要为将来可能用到加抽象层」"),
]
y = Cm(4.8)
for bullet, key, val in points:
    add_text(s, Cm(2), y, Cm(0.8), Cm(0.8),
             bullet, size=18, bold=True, color=ORANGE)
    add_text(s, Cm(2.8), y, Cm(12), Cm(0.8),
             key, size=14, bold=True, color=DARK)
    add_text(s, Cm(2.8), y + Cm(0.9), Cm(25), Cm(0.8),
             val, size=11, color=GRAY)
    y += Cm(2.3)
# CLAUDE.md sample
add_rect(s, Cm(20), Cm(4.5), Cm(12.5), Cm(12), LIGHT_BG)
add_text(s, Cm(20.3), Cm(4.7), Cm(12), Cm(0.8),
         "CLAUDE.md 内含 8 节：", size=11, bold=True, color=BRAND)
sections = [
    "1. 项目目标",
    "2. 技术栈",
    "3. 数据源与已知约束 ⚠️",
    "4. 目录结构",
    "5. 运行约定",
    "6. 编码风格",
    "7. 已知环境注意事项",
    "8. 路线图",
]
y = Cm(6)
for sec in sections:
    add_text(s, Cm(20.5), y, Cm(11.5), Cm(0.7),
             sec, size=11, color=DARK)
    y += Cm(1.1)
add_footer(s, 14, TOTAL)

# --- Slide 15: Bug 自愈 ① ---
s = blank_slide()
title_bar(s, "Bug 自愈 ① · akshare 日期格式",
          "AI 自己读原始数据、推断根因、自动修复", brand_color=RED)
# Symptom
add_rect(s, Cm(2), Cm(3.3), Cm(9.5), Cm(13), LIGHT_BG)
add_text(s, Cm(2.3), Cm(3.5), Cm(9), Cm(0.7),
         "症状", size=14, bold=True, color=RED)
add_text(s, Cm(2.3), Cm(4.5), Cm(9), Cm(2),
         "海关数据 date 列全是 NaT\n（解析失败）",
         size=11, color=DARK)

# Diagnosis
add_rect(s, Cm(12), Cm(3.3), Cm(9.5), Cm(13), LIGHT_BG)
add_text(s, Cm(12.3), Cm(3.5), Cm(9), Cm(0.7),
         "AI 诊断（自主行为）", size=14, bold=True, color=ORANGE)
add_text(s, Cm(12.3), Cm(4.5), Cm(9), Cm(4),
         "调原始接口：\nraw = ak.macro_china_hgjck()\n→ '2026年05月份'\n\n推理：\n中文月份格式\npd.to_datetime 默认不支持",
         size=10.5, color=DARK)

# Fix
add_rect(s, Cm(22), Cm(3.3), Cm(10), Cm(13), LIGHT_BG)
add_text(s, Cm(22.3), Cm(3.5), Cm(9), Cm(0.7),
         "自动修复", size=14, bold=True, color=GREEN)
add_text(s, Cm(22.3), Cm(4.5), Cm(9), Cm(8),
         "normalized = (df[date_col]\n .str.replace('年', '-')\n .str.replace('月份', ''))\n\npd.to_datetime(\n  normalized,\n  format='%Y-%m'\n)",
         size=10, color=DARK, font="Courier New")

add_text(s, Cm(2), Cm(17), Cm(30), Cm(0.8),
         "💡 学到：好的 AI debug 是「读原始数据再下结论」",
         size=14, bold=True, color=BRAND, align=PP_ALIGN.CENTER)
add_footer(s, 15, TOTAL)

# --- Slide 16: Workflow multi-agent ---
s = blank_slide()
title_bar(s, "节点 6 · Workflow 多 Agent 调研",
          "4 个并行 agent + 1 个 critique · 27.6 万 token", brand_color=ORANGE)
agents = [
    ("Agent 1", "审计 chart 函数", "哪些图能加基线、加在哪里"),
    ("Agent 2", "审计 insights 函数", "描述型 vs 比较型 · 升级到比较型"),
    ("Agent 3", "整理数据源 provenance", "agency / endpoint / 单位 / 滞后期"),
    ("Agent 4", "设计 baseline_df 管道", "如何最小侵入式接入所有图"),
]
col_w = Cm(7.2)
y = Cm(3.5)
for i, (name, role, body) in enumerate(agents):
    x = Cm(1.5) + col_w * i + Cm(0.4) * i
    add_rect(s, x, y, col_w, Cm(6.5), LIGHT_BG)
    add_rect(s, x, y, col_w, Cm(0.6), BRAND)
    add_text(s, x + Cm(0.3), y + Cm(0.05), col_w - Cm(0.6), Cm(0.6),
             name, size=11, bold=True, color=WHITE)
    add_text(s, x + Cm(0.3), y + Cm(1), col_w - Cm(0.6), Cm(1.5),
             role, size=13, bold=True, color=DARK)
    add_text(s, x + Cm(0.3), y + Cm(3.5), col_w - Cm(0.6), Cm(3),
             body, size=10.5, color=GRAY)

# Critique agent below
y2 = Cm(11)
add_rect(s, Cm(5), y2, Cm(24), Cm(4.5), ORANGE)
add_text(s, Cm(5.3), y2 + Cm(0.3), Cm(23), Cm(1),
         "Critique Agent · 综合 4 份报告，提前找出 7 个隐形坑：",
         size=14, bold=True, color=WHITE)
risks = (
    "• cohort 年度漂移   • WB 基线标签误导   • CHN 不在 OECD 报告口径\n"
    "• get_loc 重复索引崩   • auto_scale 与基线轴漂浮   • 离线样本不带警告 …"
)
add_text(s, Cm(5.3), y2 + Cm(1.5), Cm(23), Cm(3),
         risks, size=11, color=WHITE)
add_footer(s, 16, TOTAL)

# --- Slide 17: Bug 自愈 ② ---
s = blank_slide()
title_bar(s, "Bug 自愈 ② · 海关单位错位 10 万倍",
          "用户的「审美抱怨」竟是真 bug", brand_color=RED)
add_text(s, Cm(2), Cm(3.3), Cm(30), Cm(0.8),
         "用户说：「数字不符合人们审美」",
         size=14, color=DARK, bold=True)
# Wrong
add_rect(s, Cm(2), Cm(4.5), Cm(14), Cm(2.2), RED)
add_text(s, Cm(2.3), Cm(4.7), Cm(13.5), Cm(0.8),
         "❌ 之前显示", size=12, bold=True, color=WHITE)
add_text(s, Cm(2.3), Cm(5.4), Cm(13.5), Cm(1.2),
         "中国 2026-05 出口 3.77 亿亿美元",
         size=15, bold=True, color=WHITE)
# Right
add_rect(s, Cm(17), Cm(4.5), Cm(14), Cm(2.2), GREEN)
add_text(s, Cm(17.3), Cm(4.7), Cm(13.5), Cm(0.8),
         "✓ 修复后", size=12, bold=True, color=WHITE)
add_text(s, Cm(17.3), Cm(5.4), Cm(13.5), Cm(1.2),
         "中国 2026-05 出口 3,768 亿美元",
         size=15, bold=True, color=WHITE)

# Diagnosis flow
add_text(s, Cm(2), Cm(7.5), Cm(30), Cm(0.8),
         "AI 诊断 + 修复流程", size=14, bold=True, color=BRAND)
flow_items = [
    "①  调原始 akshare 返回值：3.767826e+08（数字本身）",
    "②  假设单位是亿美元 → 月度 37.7 万亿美元 ❌ 不可能",
    "③  对照公开数据：2025-05 月度出口约 3,160 亿 USD",
    "④  推断：单位实际是「千美元」（akshare 某版本悄改了）",
    "⑤  加量级检测：if median > 1e6: raw / 1e5 → 自动换算",
    "⑥  一次修对，所有派生数字（差额、滚动均值）全部正确",
]
y = Cm(8.5)
for ln in flow_items:
    add_text(s, Cm(3), y, Cm(28), Cm(0.7),
             ln, size=11, color=DARK)
    y += Cm(1.0)
add_text(s, Cm(2), Cm(16), Cm(30), Cm(0.8),
         "💡 学到：用户的「审美问题」可以是 bug 信号",
         size=13, bold=True, color=BRAND, align=PP_ALIGN.CENTER)
add_footer(s, 17, TOTAL)

# --- Slide 18: 中文本地化 ---
s = blank_slide()
title_bar(s, "节点 9 · 中文本地化 · 符合中国阅读习惯",
          "格式器、阶梯、比较表述", brand_color=ORANGE)
# Before / After table
add_rect(s, Cm(2), Cm(3.3), Cm(30), Cm(1), BRAND)
add_text(s, Cm(2.3), Cm(3.5), Cm(14), Cm(0.6),
         "❌ 之前", size=12, bold=True, color=WHITE)
add_text(s, Cm(17.3), Cm(3.5), Cm(14), Cm(0.6),
         "✓ 之后", size=12, bold=True, color=WHITE)

pairs = [
    ("1152.7 十亿美元", "1.15 万亿美元"),
    ("$ 384 B（英文混排）", "3,840 亿美元"),
    ("768.8 十亿美元", "7,688 亿美元"),
    ("0.5 十亿美元", "5 亿美元"),
    ("11,663 亿（不升档）", "1.17 万亿美元"),
    ("高于中位 170.3%（容易误读为 pp）", "是中位的 2.70 倍"),
    ("3.77 亿亿美元（真 bug）", "3,768 亿美元"),
]
y = Cm(4.5)
for i, (bad, good) in enumerate(pairs):
    bg = LIGHT_BG if i % 2 == 0 else WHITE
    add_rect(s, Cm(2), y, Cm(30), Cm(1.4), bg)
    add_text(s, Cm(2.3), y + Cm(0.3), Cm(14), Cm(0.8),
             bad, size=11, color=GRAY)
    add_text(s, Cm(17.3), y + Cm(0.3), Cm(14), Cm(0.8),
             good, size=11, bold=True, color=DARK)
    y += Cm(1.45)

add_text(s, Cm(2), Cm(17), Cm(30), Cm(0.8),
         "💡 学到：审美问题往往牵涉系统性架构 · 一个统一 formatter > 30 处补丁",
         size=12, bold=True, color=BRAND, align=PP_ALIGN.CENTER)
add_footer(s, 18, TOTAL)

# --- Slide 19: Architecture ---
s = blank_slide()
title_bar(s, "系统架构 · 一张图看清整个项目",
          "5 数据源 → fetcher → cache → transform → chart → app")
add_image(s, DIAGRAMS / "architecture.png",
          Cm(1), Cm(3.0), w=Cm(31.8))
add_footer(s, 19, TOTAL)

# --- Slide 20: 局限 ---
s = blank_slide()
title_bar(s, "三 · 局限与改进方向 · 诚实披露",
          "知道边界，才能正确使用工具", brand_color=GREEN)
limits = [
    ("数据局限", [
        "• OECD 数字贸易仅覆盖 25 个欧洲经济体（不含中美日韩）",
        "• 年度数据 1-2 年滞后；月度海关到 2026-05",
        "• 无政策 / 事件维度（关税、双边协定）",
        "• 无企业级数据（SHEIN / Temu）— 需要 BCG / Statista",
    ]),
    ("工程改进", [
        "• 拆 app.py 到 views/（目前 580 行偏长）",
        "• fetcher normalize 函数加 pytest",
        "• refresh_all.py 支持 --source 单源刷新",
        "• 加 pyproject.toml + 依赖锁定",
    ]),
    ("内容扩展", [
        "• 加入 WTO Stats（季度数据，需免费注册）",
        "• 加入欧盟 DESI 数字经济与社会指数",
        "• Comtrade 加入「中国进口」维度",
        "• 增加趋势外推（简单线性 / Prophet）",
    ]),
]
col_w = Cm(10.4)
for i, (title, items) in enumerate(limits):
    x = Cm(1.5) + col_w * i + Cm(0.3) * i
    add_rect(s, x, Cm(3.5), col_w, Cm(0.8), GREEN)
    add_text(s, x + Cm(0.3), Cm(3.6), col_w - Cm(0.5), Cm(0.7),
             title, size=13, bold=True, color=WHITE)
    add_rect(s, x, Cm(4.3), col_w, Cm(12), LIGHT_BG)
    y = Cm(4.6)
    for item in items:
        add_text(s, x + Cm(0.3), y, col_w - Cm(0.5), Cm(1.6),
                 item, size=10.5, color=DARK)
        y += Cm(1.8)
add_footer(s, 20, TOTAL)

# --- Slide 21: Vibe Coding 总结 ---
s = blank_slide()
title_bar(s, "Vibe Coding 的真实体感",
          "AI 不会替你思考，但会替你执行")
add_text(s, Cm(2), Cm(3.5), Cm(30), Cm(0.8),
         "人 / AI 真实分工", size=18, bold=True, color=BRAND)
# Two columns
add_rect(s, Cm(2), Cm(5), Cm(14.5), Cm(11), LIGHT_BG)
add_text(s, Cm(2.3), Cm(5.3), Cm(14), Cm(0.8),
         "👤 用户（30 句中文需求 + 10 次决策）",
         size=13, bold=True, color=DARK)
user_items = [
    "• 提需求（「想要数据会说话」）",
    "• 选数据源（WB / OECD / Comtrade / 海关）",
    "• 选 cohort（G20 19 国）",
    "• 选故事图（气泡 / Treemap / 桑基 / 对比折线）",
    "• 判断 bug（「数字不符合审美」 → 真 bug 信号）",
    "• 决定 Plan A vs B",
]
y = Cm(6.5)
for ln in user_items:
    add_text(s, Cm(2.5), y, Cm(13.5), Cm(0.7),
             ln, size=11, color=DARK)
    y += Cm(1.4)

add_rect(s, Cm(17.5), Cm(5), Cm(14.5), Cm(11), LIGHT_BG)
add_text(s, Cm(17.8), Cm(5.3), Cm(14), Cm(0.8),
         "🤖 AI（1500+ 行代码 + 全部文档）",
         size=13, bold=True, color=ORANGE)
ai_items = [
    "• 探查数据源连通性、试错 API endpoint",
    "• 自动诊断 + 修复 2 个真实 bug",
    "• 5 agent Workflow 调研 27.6 万 token",
    "• 写 fetcher / transform / chart / view 全栈代码",
    "• 写 CLAUDE.md / README / 方法论文档",
    "• 生成截图、架构图、交付物清单",
]
y = Cm(6.5)
for ln in ai_items:
    add_text(s, Cm(18), y, Cm(13.5), Cm(0.7),
             ln, size=11, color=DARK)
    y += Cm(1.4)

add_footer(s, 21, TOTAL)

# --- Slide 22: 谢幕 ---
s = blank_slide()
add_rect(s, 0, 0, prs.slide_width, prs.slide_height, BRAND)
add_text(s, Cm(2), Cm(5), Cm(30), Cm(2),
         "谢谢", size=72, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
add_text(s, Cm(2), Cm(9), Cm(30), Cm(1),
         "扫码访问仪表盘（部署后填充）",
         size=18, color=WHITE, align=PP_ALIGN.CENTER)
# QR code placeholder
qr_path = ROOT / "qr_dashboard.png"
if qr_path.exists():
    add_image(s, qr_path, Cm(13.5), Cm(11), w=Cm(7), h=Cm(7))
else:
    add_rect(s, Cm(13.5), Cm(11), Cm(7), Cm(7), WHITE)
    add_text(s, Cm(13.5), Cm(13.5), Cm(7), Cm(2),
             "[ 二维码 ]\n部署后填充",
             size=14, color=BRAND, align=PP_ALIGN.CENTER, bold=True)

# Save
prs.save(str(OUT))
size_kb = OUT.stat().st_size / 1024
print(f"saved {OUT}  ({size_kb:.1f} KB · {TOTAL} slides)")
