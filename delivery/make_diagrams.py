"""Generate the architecture diagram for the delivery package.

Produces two PNGs:
  delivery/diagrams/architecture.png       — 数据流（fetcher → cache → transform → chart → app）
  delivery/diagrams/ai_collaboration.png   — AI 协作流（prompt → workflow → code → bug fix）
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib import rcParams

# Chinese font setup for Windows.
rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial Unicode MS"]
rcParams["axes.unicode_minus"] = False

OUT = Path(__file__).resolve().parent / "diagrams"
OUT.mkdir(parents=True, exist_ok=True)


# ---------- Color palette ----------
COL_SOURCE = "#0B5FFF"
COL_FETCH = "#1FB6FF"
COL_TRANSFORM = "#5AC8FA"
COL_CHART = "#FFB000"
COL_APP = "#0A7B34"
COL_USER = "#102A43"


def _box(ax, x, y, w, h, text, color, *, fontsize=11, weight="normal", text_color="white"):
    rect = mpatches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02",
        linewidth=0, facecolor=color, edgecolor="none",
    )
    ax.add_patch(rect)
    ax.text(x + w / 2, y + h / 2, text,
            ha="center", va="center",
            fontsize=fontsize, color=text_color, fontweight=weight)


def _arrow(ax, x1, y1, x2, y2, *, color="#486581"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="->", color=color, lw=1.6))


# =========================================================
# 1. Data architecture
# =========================================================
def draw_architecture() -> None:
    fig, ax = plt.subplots(figsize=(13, 8.5))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 10)
    ax.axis("off")

    # Title
    ax.text(7, 9.5, "数字贸易动态仪表盘 · 系统架构",
            ha="center", fontsize=18, fontweight="bold", color="#102A43")
    ax.text(7, 9.1, "5 大数据源 → 缓存层 → 洞察层 → 图表层 → Streamlit 仪表盘",
            ha="center", fontsize=11, color="#486581")

    # ===== Row 1: Data sources =====
    sources = [
        ("World Bank\nIndicators API", "wbgapi · 4 指标 · G20"),
        ("OECD SDMX\nDigital Trade", "DT1/DT2/DOT1/DOT2"),
        ("OECD SDMX\nBATIS", "服务贸易平衡口径"),
        ("UN Comtrade\nPublic Preview", "HS × 14 目的地"),
        ("中国海关 / NBS\nvia akshare", "月度进出口"),
    ]
    for i, (name, sub) in enumerate(sources):
        x = 0.3 + i * 2.78
        _box(ax, x, 7.5, 2.4, 1.0, name, COL_SOURCE, fontsize=10, weight="bold")
        ax.text(x + 1.2, 7.3, sub, ha="center", fontsize=8.5, color="#486581")

    # ===== Row 2: Fetchers =====
    ax.text(0.3, 6.6, "fetchers/", fontsize=10, style="italic", color="#486581")
    for i in range(5):
        x = 0.3 + i * 2.78
        _arrow(ax, x + 1.2, 7.45, x + 1.2, 6.4)
        names = ["worldbank.py", "oecd.py", "oecd.py", "comtrade.py", "china_customs.py"]
        _box(ax, x, 5.8, 2.4, 0.6, names[i], COL_FETCH, fontsize=9.5)

    # Common note about fetchers
    ax.text(13.95, 6.1, "每个 fetcher 返回\n(df, meta dict)\n含 is_sample / error_reason",
            ha="right", va="center", fontsize=8, color="#486581", style="italic")

    # ===== Row 3: Cache =====
    for i in range(5):
        x = 0.3 + i * 2.78
        _arrow(ax, x + 1.2, 5.75, x + 1.2, 5.0)
    _box(ax, 0.3, 4.4, 13.4, 0.6,
         "data/cache/  ·  Parquet 缓存（@st.cache_data ttl=1h + 磁盘备份）",
         "#486581", fontsize=10, weight="bold")

    # ===== Row 4: Transform layer =====
    _arrow(ax, 7, 4.35, 7, 3.8)
    _box(ax, 0.3, 2.9, 6.4, 0.9,
         "transform/insights.py · comparators.py · formatters.py\n"
         "比较型洞察（rank/gap/ratio） · 中文美元格式（亿/千亿/万亿）",
         "#5AC8FA", fontsize=10, weight="bold")
    _box(ax, 7.3, 2.9, 6.4, 0.9,
         "charts/builders.py\n"
         "9 个 Plotly 图表函数（趋势/排名/桑基/Treemap/动画地图）",
         COL_CHART, fontsize=10, weight="bold")

    # ===== Row 5: Streamlit app =====
    _arrow(ax, 3.5, 2.85, 5.5, 2.0)
    _arrow(ax, 10.5, 2.85, 8.5, 2.0)
    _box(ax, 3, 0.9, 8, 1.0,
         "app.py + views/methodology.py\n"
         "6 个 Tab：总览 / 数字服务贸易 / OECD / 跨境电商 / 海关 / 方法论",
         COL_APP, fontsize=11, weight="bold")

    # ===== User =====
    _arrow(ax, 7, 0.85, 7, 0.4)
    ax.text(7, 0.15, "👤 课堂/答辩观众 · http://localhost:8501",
            ha="center", fontsize=10.5, color=COL_USER, fontweight="bold")

    plt.tight_layout()
    out = OUT / "architecture.png"
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"saved {out}")


# =========================================================
# 2. AI collaboration timeline
# =========================================================
def draw_ai_collaboration() -> None:
    fig, ax = plt.subplots(figsize=(14, 8.5))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 10)
    ax.axis("off")

    ax.text(7, 9.5, "AI 协作时间线 · 怎么用 Claude Code 把项目从 0 建到 100",
            ha="center", fontsize=17, fontweight="bold", color="#102A43")
    ax.text(7, 9.1, "Vibe Coding · CLAUDE.md 引导 · 工具链 · Workflow 多 agent · Bug 自愈",
            ha="center", fontsize=11, color="#486581")

    # Timeline stages
    stages = [
        ("① 环境探查", "AI 自动检测 Python/Node/pip\n推荐缺失包", "#0B5FFF"),
        ("② CLAUDE.md", "向 AI 自我介绍项目背景\n后续所有对话有上下文", "#1FB6FF"),
        ("③ 数据源探索", "5 源逐个试错\n确认免费端点 + key 限制", "#5AC8FA"),
        ("④ Bug 1: 日期格式", "akshare 返回 '2026年05月份'\nAI 诊断并修复 parser", "#FFB000"),
        ("⑤ 故事图设计", "气泡四象限 + Treemap\n+ 桑基流向 + 动画地图", "#FFB000"),
        ("⑥ Workflow 多 agent", "4 个 agent 并行调研\n+ 1 个 critique 审稿", "#7C3AED"),
        ("⑦ G20 基线 + 洞察", "比较型语句\n'中国 G20 #2/19，是中位 1.83 倍'", "#0A7B34"),
        ("⑧ Bug 2: 海关单位", "akshare 千美元被当亿美元\n放大 10 万倍 → AI 修复", "#B3261E"),
        ("⑨ 中文本地化", "亿/千亿/万亿 自动升档\nratio_to_median 智能切换", "#0A7B34"),
        ("⑩ 方法论 Tab", "5 节专业文档\n口径差异 / 引用 / 缓存状态", "#102A43"),
    ]
    # 5 stages per row
    for i, (title, body, color) in enumerate(stages):
        row, col = divmod(i, 5)
        x = 0.3 + col * 2.74
        y = 6.8 - row * 3.0
        _box(ax, x, y, 2.5, 0.7, title, color, fontsize=11, weight="bold")
        ax.text(x + 1.25, y - 0.7, body, ha="center", va="top",
                fontsize=8.5, color="#102A43")
        # Arrow to next stage within the row
        if col < 4:
            _arrow(ax, x + 2.5, y + 0.35, x + 2.74, y + 0.35)
    # Wrap-around arrow between row 1 and row 2 (drawn once, cleanly)
    _arrow(ax, 13.6, 7.15, 13.85, 7.15)
    ax.plot([13.85, 13.85, 0.05, 0.05], [7.15, 5.5, 5.5, 4.15],
            color="#486581", lw=1.6, linestyle="-")
    _arrow(ax, 0.05, 4.2, 0.3, 4.15)

    # Bottom annotation (replace 🔑 emoji to avoid font fallback boxes)
    ax.text(7, 1.6,
            "关键观察：AI 不是一次到位，而是「对话 → 试错 → 自我修复」的协作循环\n"
            "用户提供方向与决策；AI 负责实现、诊断、文档化",
            ha="center", fontsize=11, color="#102A43", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.5", facecolor="#EAF0FB",
                      edgecolor="#0B5FFF", linewidth=1.2))

    ax.text(7, 0.4,
            "10 个里程碑 · 约 8 万行对话 · 2 个真实 bug 自动修复 · "
            "27.6 万 token Workflow 调研 · 用户全程不动手写代码",
            ha="center", fontsize=10, color="#486581", style="italic")

    plt.tight_layout()
    out = OUT / "ai_collaboration.png"
    fig.savefig(out, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"saved {out}")


if __name__ == "__main__":
    draw_architecture()
    draw_ai_collaboration()
