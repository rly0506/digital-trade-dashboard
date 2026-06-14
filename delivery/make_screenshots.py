"""Generate static PNG screenshots of each story chart, headless.

Uses Plotly + kaleido — no browser needed. Saves to delivery/screenshots/.

Charts produced:
  01_overview_bubble.png       — 四象限气泡（世界格局）
  02_overview_treemap.png      — Treemap（出口规模二八格局）
  03_wb_china_vs_benchmark.png — 中国 vs G20 中位（追赶 / 领先）
  04_wb_ranking.png            — G20 排名条形图含基线
  05_comtrade_sankey.png       — 中国跨境电商出口流向桑基
  06_customs_area.png          — 月度进出口 + 差额面积图
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import plotly.io as pio

from charts.builders import (
    bar_latest_ranking, bubble_digital_landscape, china_trade_area,
    china_vs_benchmark, comtrade_partner_sankey, treemap_global_share,
)
from config import BASELINE_LABEL, G20_COUNTRIES
from fetchers import china_customs, comtrade, oecd, worldbank

OUT = Path(__file__).resolve().parent / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)

# Common export settings.
WIDTH, HEIGHT = 1600, 900
SCALE = 2


def save(fig, name: str, *, w: int = WIDTH, h: int = HEIGHT) -> None:
    if fig is None:
        print(f"  skip {name}: chart returned None")
        return
    out = OUT / name
    fig.update_layout(width=w, height=h, margin=dict(t=80, l=40, r=40, b=40),
                       font=dict(family="Microsoft YaHei, SimHei, Arial Unicode MS", size=13))
    pio.write_image(fig, str(out), width=w, height=h, scale=SCALE)
    print(f"  saved {out.name}  ({w}x{h} @{SCALE}x)")


def main() -> None:
    print("Loading data…")
    wb_internet, _ = worldbank.fetch_indicator("IT.NET.USER.ZS")
    wb_share, _ = worldbank.fetch_indicator("BX.GSR.CCIS.ZS")
    wb_export, _ = worldbank.fetch_indicator("BX.GSR.NFSV.CD")
    comtrade_df, _ = comtrade.fetch_china_exports()
    customs_df, _ = china_customs.fetch_china_trade_monthly()

    print("Rendering…")

    # 01 — bubble
    save(bubble_digital_landscape(wb_internet, wb_share, wb_export),
         "01_overview_bubble.png")

    # 02 — treemap
    save(treemap_global_share(wb_export,
                               value_label="商业服务出口 (美元)",
                               title="商业服务出口规模"),
         "02_overview_treemap.png")

    # 03 — china vs G20
    save(china_vs_benchmark(wb_share,
                             value_label="ICT 服务出口占比 (%)",
                             title="中国 vs G20 — ICT 服务出口占比"),
         "03_wb_china_vs_benchmark.png")

    # 04 — bar with baseline (Internet user share, where China sits mid-pack)
    save(bar_latest_ranking(wb_internet,
                             value_label="互联网用户占比 (%)",
                             title="互联网用户占比 — G20 排名",
                             top=12,
                             baseline_df=wb_internet,
                             baseline_label=BASELINE_LABEL),
         "04_wb_ranking.png")

    # 05 — Sankey (only renders if Comtrade has partner_code)
    save(comtrade_partner_sankey(comtrade_df),
         "05_comtrade_sankey.png", w=1700, h=950)

    # 06 — customs area
    save(china_trade_area(customs_df),
         "06_customs_area.png")

    print("done.")


if __name__ == "__main__":
    main()
