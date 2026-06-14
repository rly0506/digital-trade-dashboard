"""Methodology tab — provenance + live cache freshness."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st


SOURCE_BLOCKS = [
    {
        "title": "World Bank Open Data",
        "tag": "wb",
        "md": """
**Source / agency**: World Bank Open Data — The World Bank Group
**Endpoint**: <https://data.worldbank.org/> (queried via the `wbgapi` Python client against the World Bank Indicators API).
**License**: World Bank Open Data Terms of Use — CC-BY 4.0.

**Indicators used (verbatim)**:
- `IT.NET.USER.ZS` — Individuals using the Internet (% of population)
- `BX.GSR.CCIS.ZS` — ICT service exports (% of services exports)
- `BX.GSR.NFSV.CD` — Commercial service exports (current USD)
- `BM.GSR.NFSV.CD` — Commercial service imports (current USD)

**Cohort**: 19 G20 economies (EU excluded to avoid double-counting DE/FR/IT). Median across this cohort is the "baseline" overlaid on trend & ranking charts.

**Frequency**: annual · **Lag**: 12-18 months; services/BoP indicators refresh slower than telecom/internet penetration.

**How to read it**: Services-export shares lag goods-trade indicators by ~1 year due to slower IMF/BoP compilation — treat the latest year as **provisional**.
""",
    },
    {
        "title": "OECD — Digital Trade & BATIS (SDMX)",
        "tag": "oecd",
        "md": """
**Source / agency**: OECD Directorate for Science, Technology and Innovation (STI) + Statistics & Data Directorate (SDD).
**Endpoint**: SDMX-REST at `https://sdmx.oecd.org/public/rest/data`.
**License**: OECD Terms & Conditions — SDMX open data, generally CC-BY 4.0.

**Dataflow 1 — Digital Trade** &nbsp; `OECD.STI.DEP,DSD_DIGITAL_TRADE@DF_DIGITAL_TRADE`
- `DT1` 数字可交付服务出口 (USD million) · `DT2` 数字可交付服务出口占比 (%)
- `DOT1` 数字订购贸易出口 (USD million) · `DOT2` 数字订购贸易出口占比 (%)
- Annual from 2018 · Lag ~18-24 months · **Experimental measures — revised every release**.

**Dataflow 2 — BATIS (Balanced Trade in Services)** &nbsp; `OECD.SDD.TPS,DSD_BATIS@DF_BATIS`
- Key: `{reporters}.W......` (COUNTERPART_AREA=`W`=世界) → SERVICE=SA · FREQ=A · ADJUSTMENT=B · TRADE_FLOW ∈ {X, M}.
- Annual from 2015 · Lag ~12 months — **typically 1 year fresher than World Bank services**.

**Coverage caveat**: BATIS uses *balanced bilateral mirror estimates* — reporter and partner figures are reconciled. **Do not add BATIS to raw national BoP without double-counting**. OECD digital-trade DT/DOT series should be cited as experimental.
""",
    },
    {
        "title": "UN Comtrade (Public preview)",
        "tag": "comtrade",
        "md": """
**Source / agency**: UN Comtrade — United Nations Statistics Division
**Endpoint**: <https://comtradeplus.un.org/> (public preview at `https://comtradeapi.un.org/public/v1/preview/C/A/HS`).
**License**: UN open data, free for use with attribution.

**Query**: `reporterCode=156` (中国) · `partnerCode` = World + configured destination markets (美国、日韩港、欧洲主要市场、东盟主要市场) · `flowCode=X` (出口) · `classification=HS` · `cmdCode` = configured e-commerce-relevant HS headings.
**Frequency**: annual · default window: last 5 calendar years through current year.
**Lag**: 1-2 years for *full* annual coverage — the most recent year is partial until reporters submit.

**Limits**: free preview endpoint is **capped at 500 records / call** and **restricted to recent periods**. Premium/historical depth requires a subscription key (not used here).

**Reconciliation caveat**: HS totals are customs-declaration values — they will **not reconcile** exactly with BoP services (BATIS / WB) nor with China Customs USD monthlies (CIF/FOB, timing & classification differences).
""",
    },
    {
        "title": "China Customs / NBS — monthly (via akshare)",
        "tag": "customs",
        "md": """
**Source / agency**: General Administration of Customs of the PRC (海关总署) / National Bureau of Statistics of China (NBS).
**Endpoint**: <http://www.customs.gov.cn/> — accessed via `akshare.macro_china_hgjck()` (scrapes the NBS monthly bulletin).
**License**: Official PRC statistical bulletin (public); akshare itself is MIT-licensed but acts only as a scraper. **Cite the customs/NBS bulletin as the primary source**.

**Fields produced**: `date`, `exports_usd_100mn`, `imports_usd_100mn`, `balance_usd_100mn` (= 出口 − 进口).
**Units**: USD, expressed in **亿美元** (hundreds of millions of USD), matching the NBS bulletin convention.
**Frequency**: monthly · **Lag ~1 month** — this is the **freshest** source on the dashboard.

**Reliability defenses**: fuzzy column detection (`月份|日期|date`, `出口…金额`, `进口…金额`) + explicit `%Y-%m` parsing handle akshare/NBS column-name drift. On failure, deterministic offline sample from 2019-01 with `is_sample=True`.

**Reconciliation caveat**: customs uses CIF/FOB valuation in 亿美元 — totals do not match Comtrade HS-USD or BATIS services. Use this series as a **momentum** signal, not for cross-source level reconciliation.
""",
    },
]


def render_status_table(metas: list[dict], cache_dir: Path) -> None:
    """A live table of every cached source: status / rows / freshness / file."""
    rows = []
    status_labels = {
        "live": "🟢 实时",
        "cache": "🗄️ 缓存",
        "seed": "🌱 预置真实数据",
        "partial": "🟡 部分实时",
        "sample": "⚠️ 离线样本",
        "no_data": "⚪ 无数据",
    }
    for meta in metas:
        if not meta:
            continue
        fetched = meta.get("fetched_at")
        when = fetched.astimezone().strftime("%Y-%m-%d %H:%M") if isinstance(fetched, datetime) else "—"
        coverage = ""
        if meta.get("year_min") is not None and meta.get("year_max") is not None:
            coverage = f"{meta['year_min']} → {meta['year_max']}"
        elif meta.get("date_min") is not None and meta.get("date_max") is not None:
            try:
                coverage = (f"{meta['date_min'].strftime('%Y-%m')} → "
                            f"{meta['date_max'].strftime('%Y-%m')}")
            except Exception:
                coverage = "—"
        rows.append({
            "数据源": meta["source"]["label"],
            "状态": status_labels.get(
                meta.get("status") or ("sample" if meta.get("is_sample") else "live"),
                "—",
            ),
            "行数": meta.get("rows", 0),
            "覆盖范围": coverage,
            "本地缓存更新": when,
            "错误/说明": meta.get("error_reason") or "",
        })
    if not rows:
        st.info("尚未加载任何数据。")
        return
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    # Live cache disk footprint
    parquets = list(cache_dir.glob("*.parquet"))
    if parquets:
        total_kb = sum(p.stat().st_size for p in parquets) / 1024
        st.caption(f"💾 缓存目录：`{cache_dir}` · {len(parquets)} 个 Parquet 文件 · "
                   f"{total_kb:.1f} KB")


def render(all_metas: list[dict], cache_dir: Path) -> None:
    """Top-level entry: render the entire methodology tab."""
    st.subheader("📚 方法论与数据出处")
    st.caption("数据如何获得 · 单位与口径 · 已知滞后期 · 跨源不可比之处 · 实时缓存状态")

    # ---- Live cache status — the honest "is this real?" panel ----
    st.markdown("#### 1. 实时数据源状态")
    render_status_table(all_metas, cache_dir)

    # ---- The G20 cohort explainer ----
    st.markdown("#### 2. 基线口径（G20 中位数）")
    st.markdown(
        "本仪表盘所有「中位数」基线均按 **G20 19 国** 计算（不含 EU 整体，以避免与 DE/FR/IT 双计）。"
        "每年取在 *窗口期内* 都有报告的国家计算中位，**避免分母随报告滞后漂移**。"
        "基线作为虚线叠加在趋势 / 排名图上，便于一眼判断「领先 vs 追赶」。"
    )

    st.markdown("#### 3. 各数据源详细出处")
    for block in SOURCE_BLOCKS:
        with st.expander(f"📊 {block['title']}", expanded=False):
            st.markdown(block["md"])

    st.markdown("#### 4. 跨源不可比清单（重要）")
    st.warning(
        "- 同一年「中国服务出口」在 World Bank、BATIS、海关之间可能差几百亿美元 — "
        "因为 BoP / 平衡口径 / 海关 CIF-FOB 是 **三种不同口径**\n"
        "- HS 货物贸易（Comtrade）和服务贸易（BATIS / WB）口径完全不同，**不可相加**\n"
        "- OECD 数字贸易 DT/DOT 是 **实验性指标**，每次发布会修订历史值\n"
        "- 月度海关 vs 年度 Comtrade USD 总额会有差异，因为汇率 / 时点 / 价格基准不同"
    )

    st.markdown("#### 5. 引用建议")
    st.code(
        "World Bank Open Data (CC-BY 4.0).\n"
        "OECD Digital Trade Statistics & BATIS, OECD SDMX.\n"
        "UN Comtrade Plus (public preview), United Nations Statistics Division.\n"
        "中华人民共和国海关总署月度统计公报，via akshare.",
        language="text",
    )
