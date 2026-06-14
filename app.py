"""Streamlit dashboard entry point.

Run:  streamlit run app.py
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
import streamlit as st

from charts.builders import (
    animated_choropleth, bar_latest_ranking, bubble_digital_landscape,
    china_trade_area, china_vs_benchmark, choropleth_world,
    comtrade_growth_quadrant, comtrade_market_heatmap,
    comtrade_partner_sankey, comtrade_partner_share_bars,
    hs_stacked_bar, hs_time_machine_pies,
    line_country_trend, treemap_global_share,
)
from config import (BASELINE_LABEL, COMTRADE_PARTNERS, COUNTRY_NAMES_CN,
                    DEFAULT_COMTRADE_PARTNERS, FOCUS_COUNTRIES,
                    G20_COUNTRIES, HS_CODES, WB_INDICATORS)
from fetchers import china_customs, comtrade, oecd, worldbank
from fetchers.oecd import DIGITAL_MEASURES
from transform.insights import (
    comtrade_deep_metrics, comtrade_headline, customs_headline,
    demo_takeaways, oecd_digital_headline, overview_kpis, wb_headline,
)

st.set_page_config(page_title="数字贸易动态仪表盘",
                   page_icon="🌐", layout="wide",
                   initial_sidebar_state="expanded")

# ---------- Global CSS polish ----------
st.markdown("""
<style>
.hero {
    background: linear-gradient(135deg, #0B5FFF 0%, #1FB6FF 100%);
    padding: 28px 32px; border-radius: 14px; color: white;
    margin-bottom: 18px;
}
.hero h1 { color: white; margin: 0 0 6px 0; font-size: 30px; }
.hero p  { color: #E8F1FF; margin: 0; font-size: 15px; }
.kpi-card {
    background: white; border: 1px solid #E3E8EF; border-radius: 12px;
    padding: 16px 18px; box-shadow: 0 2px 6px rgba(16,42,67,0.04);
    height: 100%;
}
.kpi-label   { color: #486581; font-size: 13px; margin-bottom: 6px; }
.kpi-value   { color: #102A43; font-size: 26px; font-weight: 700; }
.kpi-delta-up   { color: #0A7B34; font-size: 13px; font-weight: 600; }
.kpi-delta-down { color: #B3261E; font-size: 13px; font-weight: 600; }
.kpi-caption    { color: #829AB1; font-size: 11px; margin-top: 4px; }
.takeaway-card {
    background: #FFFFFF; border: 1px solid #D9E2EC; border-left: 4px solid #0B5FFF;
    border-radius: 8px; padding: 14px 16px; min-height: 132px;
    box-shadow: 0 2px 8px rgba(16,42,67,0.04);
}
.takeaway-title { color: #486581; font-size: 12px; font-weight: 700; margin-bottom: 8px; }
.takeaway-value { color: #102A43; font-size: 24px; font-weight: 800; line-height: 1.15; margin-bottom: 8px; }
.takeaway-body { color: #334E68; font-size: 13px; line-height: 1.45; }
.badge {
    display: inline-block; padding: 3px 10px; border-radius: 999px;
    font-size: 11px; font-weight: 600; margin-right: 6px;
}
.badge-live   { background: #E6F4EA; color: #137333; }
.badge-cache  { background: #EAF0FB; color: #0B5FFF; }
.badge-partial { background: #FFF8DB; color: #8A5A00; }
.badge-empty { background: #EEF2F6; color: #486581; }
.badge-sample { background: #FFF4E5; color: #B45309; }
.badge-source { background: #EAF0FB; color: #0B5FFF; }
</style>
""", unsafe_allow_html=True)


def _name(iso: str) -> str:
    """ISO3 → 中文国家名，找不到回退原 ISO 码。"""
    return COUNTRY_NAMES_CN.get(iso, iso)


# ---------- Cached loaders ----------
@st.cache_data(ttl=3600, show_spinner=False)
def load_wb(indicator: str):
    return worldbank.fetch_indicator(indicator)


@st.cache_data(ttl=3600, show_spinner=False)
def load_comtrade(hs_codes: tuple[str, ...], years: tuple[int, ...],
                  partner_codes: tuple[str, ...]):
    return comtrade.fetch_china_exports(list(hs_codes), list(years), list(partner_codes))


@st.cache_data(ttl=3600, show_spinner=False)
def load_customs():
    return china_customs.fetch_china_trade_monthly()


@st.cache_data(ttl=3600, show_spinner=False)
def load_oecd_digital():
    return oecd.fetch_digital_trade()


@st.cache_data(ttl=3600, show_spinner=False)
def load_oecd_batis():
    return oecd.fetch_services_bilateral()


# ---------- Helpers ----------
def freshness_badge(meta: dict) -> str:
    src = meta["source"]
    status = meta.get("status") or ("sample" if meta.get("is_sample") else "live")
    status_map = {
        "live": ("badge-live", "🟢 实时数据"),
        "cache": ("badge-cache", "🗄️ 缓存数据"),
        "seed": ("badge-cache", "🌱 预置真实数据"),
        "partial": ("badge-partial", "🟡 部分实时"),
        "sample": ("badge-sample", "⚠️ 示例数据"),
        "no_data": ("badge-empty", "⚪ 查询无数据"),
    }
    cls, label = status_map.get(status, ("badge-empty", status))
    live = f'<span class="badge {cls}">{label}</span>'
    src_html = (f'<span class="badge badge-source">'
                f'<a href="{src["url"]}" target="_blank" '
                f'style="color:inherit;text-decoration:none;">📊 {escape(src["label"])}</a></span>')
    fetched = meta.get("fetched_at")
    when = ""
    if isinstance(fetched, datetime):
        local = fetched.astimezone().strftime("%Y-%m-%d %H:%M")
        when = f'<span style="color:#829AB1;font-size:11px;">更新于 {local}</span>'
    reason = meta.get("error_reason")
    reason_html = ""
    if reason:
        short = escape(str(reason)[:100])
        reason_html = f'<span style="color:#B45309;font-size:11px;margin-left:6px;">原因：{short}</span>'
    return f"{live}{src_html}{when}{reason_html}"


def render_data_status_notes(metas: list[dict]) -> None:
    for meta in metas:
        if not meta:
            continue
        status = meta.get("status") or ("sample" if meta.get("is_sample") else "live")
        label = meta["source"]["label"]
        reason = meta.get("error_reason")
        suffix = f" 原因：{reason}" if reason else ""
        if status == "sample":
            st.warning(f"{label}：API 获取失败，当前显示离线示例数据；结论仅用于演示。{suffix}")
        elif status == "partial":
            st.warning(f"{label}：部分年份或请求失败，当前显示已成功返回的数据。{suffix}")
        elif status == "no_data":
            st.info(f"{label}：请求成功但没有返回符合条件的数据。")


def comtrade_category_scope(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=["year", "hs_code", "hs_label", "value_usd"])
    plot = df.copy()
    if "partner_code" in plot.columns and "0" in set(plot["partner_code"].astype(str)):
        plot = plot[plot["partner_code"].astype(str) == "0"].copy()
    return (plot.groupby(["year", "hs_code", "hs_label"], as_index=False)["value_usd"]
                .sum())


def render_kpis(kpis: list[dict]) -> None:
    if not kpis:
        st.info("KPI 数据加载中…")
        return
    cols = st.columns(len(kpis))
    for col, k in zip(cols, kpis):
        delta = k.get("delta", "")
        delta_cls = "kpi-delta-up" if delta.startswith("+") else "kpi-delta-down"
        col.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">{k['label']}</div>
            <div class="kpi-value">{k['value']}</div>
            <div class="{delta_cls}">{delta}</div>
            <div class="kpi-caption">{k.get('caption','')}</div>
        </div>
        """, unsafe_allow_html=True)


def render_insights(bullets: list[str]) -> None:
    if not bullets:
        return
    st.markdown("#### 💡 自动洞察")
    for b in bullets:
        st.markdown(f"- {b}")


def render_takeaways(cards: list[dict]) -> None:
    if not cards:
        return
    cols = st.columns(len(cards))
    for col, card in zip(cols, cards):
        col.markdown(f"""
        <div class="takeaway-card">
            <div class="takeaway-title">{escape(str(card['title']))}</div>
            <div class="takeaway-value">{escape(str(card['value']))}</div>
            <div class="takeaway-body">{escape(str(card['body']))}</div>
        </div>
        """, unsafe_allow_html=True)


# ---------- Layout ----------
def main() -> None:
    st.markdown("""
    <div class="hero">
      <h1>🌐 数字贸易动态仪表盘</h1>
      <p>跨境电商 × 数字服务贸易 · 实时整合 世界银行 · UN Comtrade · 中国海关</p>
    </div>
    """, unsafe_allow_html=True)

    with st.sidebar:
        st.header("🎛️ 筛选器")
        indicator = st.selectbox(
            "世界银行指标",
            options=list(WB_INDICATORS.keys()),
            format_func=lambda c: f"{c} — {WB_INDICATORS[c]}",
        )
        selected_countries = st.multiselect(
            "关注国家", options=list(FOCUS_COUNTRIES.keys()),
            default=["CHN", "USA", "DEU", "JPN", "KOR"],
            format_func=lambda c: f"{FOCUS_COUNTRIES[c]} ({c})",
        )
        hs_pick = st.multiselect(
            "HS 品类（中国出口）",
            options=list(HS_CODES.keys()),
            default=list(HS_CODES.keys())[:8],
            format_func=lambda c: f"{c} {HS_CODES[c]}",
        )
        partner_pick = st.multiselect(
            "出口目的地（Comtrade）",
            options=list(COMTRADE_PARTNERS.keys()),
            default=DEFAULT_COMTRADE_PARTNERS,
            format_func=lambda c: f"{COMTRADE_PARTNERS[c]['label']} · {COMTRADE_PARTNERS[c]['group']}",
        )
        years_pick = st.slider("Comtrade 年份范围", 2014, 2025, (2018, 2024))
        st.divider()
        if st.button("🔄 清空缓存并刷新", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
        st.caption("数据缓存 1 小时；点击按钮强制重取。")

    # ---- Load everything once for the overview ----
    wb_dfs: dict[str, pd.DataFrame] = {}
    wb_metas: dict[str, dict] = {}
    for code in WB_INDICATORS:
        df, meta = load_wb(code)
        wb_dfs[code] = df
        wb_metas[code] = meta
    years_range = tuple(range(years_pick[0], years_pick[1] + 1))
    comtrade_df, comtrade_meta = (load_comtrade(tuple(hs_pick), years_range, tuple(partner_pick))
                                   if hs_pick and partner_pick else (pd.DataFrame(), {}))
    customs_df, customs_meta = load_customs()
    oecd_digital_df, oecd_digital_meta = load_oecd_digital()
    oecd_batis_df, oecd_batis_meta = load_oecd_batis()

    # Aggregate metadata once for the methodology tab + overview status panel.
    all_metas = (*wb_metas.values(), comtrade_meta, customs_meta,
                 oecd_digital_meta, oecd_batis_meta)

    # ---- Top-level Tabs ----
    tab0, tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🏠 总览",
        "📈 数字服务贸易",
        "🆕 OECD 数字贸易",
        "📦 跨境电商品类",
        "🇨🇳 中国月度进出口",
        "📚 方法论",
    ])

    # ===== TAB 0: OVERVIEW =====
    with tab0:
        st.subheader("一图看懂今日数字贸易")
        kpis = overview_kpis(wb_dfs, comtrade_df, customs_df,
                             oecd_digital_df=oecd_digital_df,
                             oecd_batis_df=oecd_batis_df)
        render_kpis(kpis)

        takeaways = demo_takeaways(
            wb_dfs, comtrade_df, customs_df,
            oecd_digital_df=oecd_digital_df,
        )
        if takeaways:
            st.markdown("### 演示速读")
            render_takeaways(takeaways)

        st.markdown("---")
        st.markdown("### 中国跨境电商：规模、流向、增长")
        c1, c2 = st.columns([1, 1.35])
        market_bar = comtrade_partner_share_bars(comtrade_df)
        if market_bar is not None:
            c1.plotly_chart(market_bar, use_container_width=True, key="overview_comtrade_market_bar")
        growth_map = comtrade_growth_quadrant(comtrade_df)
        if growth_map is not None:
            c2.plotly_chart(growth_map, use_container_width=True, key="overview_comtrade_growth_quadrant")

        # ----- STORY CHART 1: 全球数字贸易格局散点气泡图 -----
        st.markdown("---")
        st.markdown("### 💡 故事一：数字基础设施 → 数字贸易表现 → 经济规模")
        st.caption("一张图回答：互联网越普及，国家的数字服务出口表现就越好吗？气泡大小代表服务出口规模。")
        bubble = bubble_digital_landscape(
            wb_dfs.get("IT.NET.USER.ZS", pd.DataFrame()),
            wb_dfs.get("BX.GSR.CCIS.ZS", pd.DataFrame()),
            wb_dfs.get("BX.GSR.NFSV.CD", pd.DataFrame()),
        )
        if bubble is not None:
            st.plotly_chart(bubble, use_container_width=True, key="overview_bubble_landscape")
            st.info("📖 **怎么读这张图**：右上象限 = 数字化高 + 数字贸易表现强；右下 = 互联网普及但 ICT 出口占比低（服务贸易尚未数字化）；"
                    "气泡越大代表该国服务出口体量越大。中国位置揭示了「高基础设施 vs 出口结构数字化」的真实落点。")
        else:
            st.warning("故事图数据缺失，请先刷新缓存。")

        # ----- STORY CHART 2: 全球数字服务出口格局 Treemap -----
        st.markdown("---")
        st.markdown("### 💡 故事二：全球数字服务出口的「二八格局」")
        st.caption("Treemap 面积 = 出口规模占比。看清前 N 国占了全球多少。")
        tree = treemap_global_share(
            wb_dfs.get("BX.GSR.NFSV.CD", pd.DataFrame()),
            value_label="商业服务出口 (美元)",
            title="商业服务出口规模",
        )
        if tree is not None:
            st.plotly_chart(tree, use_container_width=True, key="overview_treemap_global_share")
            st.info("📖 **怎么读这张图**：服务贸易高度集中 — 头部几国占据样本国合计的大部分份额。"
                    "中国在体量上跻身前列，但下一张图会揭示「质量」维度的差异。")

        # ----- 自动洞察 -----
        st.markdown("---")
        bullets = []
        bullets += oecd_digital_headline(oecd_digital_df, meta=oecd_digital_meta)
        bullets += wb_headline(wb_dfs.get("IT.NET.USER.ZS", pd.DataFrame()),
                               WB_INDICATORS["IT.NET.USER.ZS"],
                               meta=wb_metas.get("IT.NET.USER.ZS"))
        bullets += comtrade_headline(comtrade_df, meta=comtrade_meta) if not comtrade_df.empty else []
        bullets += customs_headline(customs_df, meta=customs_meta)
        render_insights(bullets)

        # ----- 数据源状态 -----
        st.markdown("---")
        st.markdown("##### 📡 数据源状态")
        any_sample = any(m.get("is_sample") for m in all_metas if m)
        for meta in all_metas:
            if not meta:
                continue
            st.markdown(freshness_badge(meta), unsafe_allow_html=True)
        render_data_status_notes(list(all_metas))
        if any_sample:
            st.warning("部分数据当前使用离线样本（联网或 API 受限时）。"
                       "样本仅用于演示，不代表真实统计。")

    # ===== TAB 1: WORLD BANK =====
    with tab1:
        st.markdown(freshness_badge(wb_metas[indicator]), unsafe_allow_html=True)
        wb_df = wb_dfs[indicator]
        if selected_countries:
            wb_df = wb_df[wb_df["country"].isin(selected_countries)]
        if wb_df.empty:
            st.warning("无数据。")
        else:
            label = WB_INDICATORS[indicator]
            render_insights(wb_headline(wb_df, label, meta=wb_metas[indicator]))

            # China vs benchmark — the headline comparison
            bench = china_vs_benchmark(
                wb_dfs[indicator], value_label=label,
                title=f"中国 vs 同业 — {label}",
            )
            if bench is not None:
                st.plotly_chart(bench, use_container_width=True, key=f"wb_benchmark_{indicator}")
                st.caption("📖 蓝色加粗线为中国，灰线为四大对照国，虚线为 G20 同业中位数。"
                           "看中国线相对中位数的位置即可判断「领先 / 追赶」。")

            c1, c2 = st.columns(2)
            c1.plotly_chart(line_country_trend(
                wb_df, value_label=label,
                title=f"趋势 — {label}",
                baseline_df=wb_dfs[indicator],
                baseline_label=BASELINE_LABEL,
                baseline_cohort=G20_COUNTRIES,
            ), use_container_width=True, key=f"wb_trend_{indicator}")
            c2.plotly_chart(bar_latest_ranking(
                wb_df, value_label=label,
                title=f"最新排名 — {label}",
                baseline_df=wb_dfs[indicator],
                baseline_label=BASELINE_LABEL,
            ), use_container_width=True, key=f"wb_ranking_{indicator}")

            # Animated map — the storytelling map
            anim = animated_choropleth(
                wb_dfs[indicator], value_label=label,
                title=f"{label}",
            )
            if anim is not None:
                st.plotly_chart(anim, use_container_width=True, key=f"wb_animation_{indicator}")
                st.caption("▶️ 点击播放按钮，看十几年间全球分布的演变。")

            with st.expander("查看原始数据 / 下载"):
                st.dataframe(wb_df, use_container_width=True)
                st.download_button("⬇️ 下载 CSV",
                                   wb_df.to_csv(index=False).encode("utf-8-sig"),
                                   file_name=f"{indicator}.csv", mime="text/csv")

    # ===== TAB 2: OECD DIGITAL TRADE (newest authoritative source) =====
    with tab2:
        st.markdown(freshness_badge(oecd_digital_meta), unsafe_allow_html=True)
        st.markdown(freshness_badge(oecd_batis_meta), unsafe_allow_html=True)
        if oecd_digital_df.empty:
            st.warning("无 OECD 数字贸易数据。")
        else:
            render_insights(oecd_digital_headline(oecd_digital_df, meta=oecd_digital_meta))

            # OECD DF_DIGITAL_TRADE only covers ~25 OECD-EU economies — the global
            # sidebar focus list (which includes CHN/USA/JPN/KOR) intersects with
            # just DEU/FRA/ITA here. So this tab needs its own country picker,
            # defaulting to the OECD top economies for the latest year.
            measure_pick = st.selectbox(
                "OECD 数字贸易指标",
                options=list(DIGITAL_MEASURES.keys()),
                format_func=lambda c: f"{c} — {DIGITAL_MEASURES[c]}",
            )
            sub = oecd_digital_df[oecd_digital_df["measure"] == measure_pick].copy()
            label = DIGITAL_MEASURES[measure_pick]
            oecd_iso = sorted([c for c in sub["country"].unique() if c != "OECD"])
            latest_year = int(sub["year"].max()) if not sub.empty else 0

            # Smart default = top 6 by latest-year value (excluding "OECD" aggregate).
            default_pick = (sub[(sub["year"] == latest_year) &
                                (sub["country"].isin(oecd_iso))]
                                .sort_values("value", ascending=False)
                                .head(6)["country"].tolist())

            sidebar_overlap = [c for c in selected_countries if c in oecd_iso]
            st.info(
                "ℹ️ **OECD `DF_DIGITAL_TRADE` 数据集仅覆盖约 25 个欧洲/OECD 经济体** —"
                f" 包含国家：{', '.join(_name(c) for c in oecd_iso[:8])} 等共 {len(oecd_iso)} 国。"
                "中国、美国、日本、英国、韩国等不在此数据集覆盖范围内（OECD 数字贸易"
                "为实验性指标，覆盖正在逐步扩展）。中国维度请见「📈 数字服务贸易」"
                "（World Bank ICT 出口占比）。"
            )
            if sidebar_overlap and sidebar_overlap != selected_countries:
                missing = [c for c in selected_countries if c not in oecd_iso]
                if missing:
                    st.caption(
                        f"⚠️ 您侧边栏选中的 {', '.join(_name(c) for c in missing)} "
                        f"不在 OECD 数据集中，下方图表默认展示该数据集中报告值最高的 6 国。"
                    )

            oecd_pick = st.multiselect(
                "OECD 数字贸易 — 显示的国家",
                options=oecd_iso,
                default=default_pick,
                format_func=lambda c: f"{_name(c)} ({c})",
                key=f"oecd_country_pick_{measure_pick}",
            )

            sub_focus = sub[sub["country"].isin(oecd_pick)] if oecd_pick else sub
            n_oecd = sub["country"].nunique()
            oecd_label = f"OECD 中位数 (n={n_oecd})"
            c1, c2 = st.columns(2)
            if not sub_focus.empty:
                c1.plotly_chart(line_country_trend(
                    sub_focus, value_label=label,
                    title=f"OECD — {label}（趋势）",
                    baseline_df=sub,
                    baseline_label=oecd_label,
                ), use_container_width=True, key=f"oecd_trend_{measure_pick}")
                c2.plotly_chart(bar_latest_ranking(
                    sub, value_label=label,
                    title=f"OECD — {label}（排名）",
                    top=15,
                    baseline_df=sub,
                    baseline_label=oecd_label,
                ), use_container_width=True, key=f"oecd_ranking_{measure_pick}")
                with st.expander("查看 OECD 原始数据 / 下载"):
                    st.dataframe(sub, use_container_width=True)
                    st.download_button("⬇️ 下载 CSV",
                                       sub.to_csv(index=False).encode("utf-8-sig"),
                                       file_name=f"oecd_digital_{measure_pick}.csv",
                                       mime="text/csv")
            else:
                st.warning("请至少选择一个 OECD 数据集中的国家。")

        # BATIS — services trade exports/imports vs World, latest 1-year fresher than WB
        if not oecd_batis_df.empty:
            st.divider()
            st.subheader("OECD BATIS — 服务贸易（含 2024 数据）")
            focus_batis = (oecd_batis_df[oecd_batis_df["country"].isin(selected_countries)]
                           if selected_countries else oecd_batis_df)
            if not focus_batis.empty:
                # BATIS values are in millions of USD; divide by 100 for 亿美元
                # (1 百万 = 0.01 亿).
                exp_df = focus_batis[focus_batis["flow"] == "X"].copy()
                exp_df["value"] = exp_df["value"] / 100
                all_exp = oecd_batis_df[oecd_batis_df["flow"] == "X"].copy()
                all_exp["value"] = all_exp["value"] / 100
                n_batis = all_exp["country"].nunique()
                st.plotly_chart(line_country_trend(
                    exp_df, value_label="服务出口 (亿美元)",
                    title="服务贸易出口趋势 — OECD BATIS",
                    baseline_df=all_exp,
                    baseline_label=f"OECD BATIS 中位数 (n={n_batis})",
                ), use_container_width=True, key="oecd_batis_services_export")

    # ===== TAB 3: COMTRADE =====
    with tab3:
        if comtrade_meta:
            st.markdown(freshness_badge(comtrade_meta), unsafe_allow_html=True)
        if comtrade_df.empty:
            st.warning("请至少选择一个 HS 品类和一个出口目的地。")
        else:
            st.subheader("中国跨境电商深度拆解")
            metrics = comtrade_deep_metrics(comtrade_df)
            render_kpis(metrics)
            render_insights(comtrade_headline(comtrade_df, meta=comtrade_meta))

            st.markdown("---")
            st.markdown("### 1. 规模与结构：哪些品类撑起出口")
            st.plotly_chart(hs_stacked_bar(comtrade_df), use_container_width=True, key="comtrade_hs_stacked_bar")
            time_machine = hs_time_machine_pies(comtrade_df)
            if time_machine is not None:
                st.plotly_chart(time_machine, use_container_width=True, key="comtrade_time_machine_pies")
                st.info("📖 **怎么读这张图**：比较首尾年份的品类份额，能快速看到中国跨境电商出口从「电子硬件」向「服饰、美妆、配件」等长尾品类扩散，或反过来更集中。")

            st.markdown("---")
            st.markdown("### 2. 流向：卖给谁，哪些市场最重要")
            c1, c2 = st.columns([0.92, 1.08])
            market_bar = comtrade_partner_share_bars(comtrade_df)
            if market_bar is not None:
                c1.plotly_chart(market_bar, use_container_width=True, key="comtrade_market_bar")
            sankey = comtrade_partner_sankey(comtrade_df)
            if sankey is not None:
                c2.plotly_chart(sankey, use_container_width=True, key="comtrade_partner_sankey")
                st.info("📖 **怎么读这张图**：左侧是中国出口，中间是主力 HS 品类，右侧是目的地市场组；线越粗，说明该品类流向该市场的金额越大。")

            st.markdown("---")
            st.markdown("### 3. 机会：高份额主力与高增速新星")
            c1, c2 = st.columns([1.08, 0.92])
            heatmap = comtrade_market_heatmap(comtrade_df)
            if heatmap is not None:
                c1.plotly_chart(heatmap, use_container_width=True, key="comtrade_market_heatmap")
            growth = comtrade_growth_quadrant(comtrade_df)
            if growth is not None:
                c2.plotly_chart(growth, use_container_width=True, key="comtrade_growth_quadrant")

            st.markdown("---")
            category_df = comtrade_category_scope(comtrade_df)
            pivot = (category_df.assign(value_yi=lambda d: d["value_usd"] / 1e8)
                                .pivot_table(index="hs_label", columns="year",
                                             values="value_yi", aggfunc="sum")
                                .round(1))
            st.subheader("按品类 × 年份（亿美元）")
            st.dataframe(pivot, use_container_width=True)
            st.download_button("⬇️ 下载 CSV",
                               comtrade_df.to_csv(index=False).encode("utf-8-sig"),
                               file_name="comtrade_china_exports.csv", mime="text/csv")
            st.caption("⚠️ 未使用 UN Comtrade API key 时仅可调用免费公开端点（数据范围受限）。")

    # ===== TAB 4: CHINA CUSTOMS =====
    with tab4:
        st.markdown(freshness_badge(customs_meta), unsafe_allow_html=True)
        if customs_df.empty:
            st.warning("无数据。")
        else:
            render_insights(customs_headline(customs_df, meta=customs_meta))
            st.plotly_chart(china_trade_area(customs_df), use_container_width=True, key="customs_trade_area")
            recent = customs_df.tail(12).copy()
            recent["date"] = recent["date"].dt.strftime("%Y-%m")
            st.subheader("最近 12 个月")
            st.dataframe(recent.set_index("date"), use_container_width=True)
            st.download_button("⬇️ 下载 CSV",
                               customs_df.to_csv(index=False).encode("utf-8-sig"),
                               file_name="china_trade_monthly.csv", mime="text/csv")

    # ===== TAB 5: METHODOLOGY =====
    with tab5:
        from views import methodology
        from config import CACHE_DIR
        methodology.render(
            list(all_metas),
            cache_dir=CACHE_DIR,
        )


if __name__ == "__main__":
    main()
else:
    # Streamlit Cloud runs the script directly via `streamlit run app.py`, so
    # `__name__` is NOT "__main__". Call main() here too, but with a safety net
    # that turns any startup exception into a visible in-page message instead of
    # the generic "Oh no. Error running app." banner.
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        import traceback
        st.error("⚠️ 仪表盘启动出错（已使用兜底数据继续渲染）")
        st.write(f"**错误类型**：`{type(exc).__name__}`")
        st.write(f"**错误信息**：{exc}")
        with st.expander("查看完整堆栈（用于报 issue）"):
            st.code(traceback.format_exc(), language="text")
        st.info(
            "**这通常意味着 Streamlit Cloud 临时网络不通**或某个数据源 API 暂时挂了。"
            "请刷新页面重试 — 我们的离线兜底已经准备好真实历史数据。"
        )
