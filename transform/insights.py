"""Comparative insights — bullets that say something a glance at the chart can't.

Principle: every bullet must declare its cohort. "中国排第 3" alone is useless;
"中国在 G20 中排第 3（n=19）" is honest.
"""
from __future__ import annotations

import pandas as pd

from config import COUNTRY_NAMES_CN, FOCUS_COUNTRIES, G20_COUNTRIES

from .comparators import (
    change_over_years, gap_convergence, gap_to_median,
    is_sample, latest_snapshot, rank_within,
)
from .formatters import pct, pct_plain, ratio_to_median, usd, usd_signed

# Default cohort for all WB / OECD-non-specific bullets.
COHORT = G20_COUNTRIES
COHORT_LABEL = f"G20 (n={len(G20_COUNTRIES)})"


def _name(code: str) -> str:
    return COUNTRY_NAMES_CN.get(code, code)


def _sample_warning(meta: dict | None) -> list[str]:
    if is_sample(meta):
        return ["⚠️ **当前为离线示例数据**，以下结论仅用于展示界面，不代表真实统计。"]
    return []


def _comtrade_category_scope(df: pd.DataFrame) -> pd.DataFrame:
    """Use World totals when present; otherwise aggregate selected partners."""
    if df is None or df.empty:
        return pd.DataFrame(columns=["year", "hs_code", "hs_label", "value_usd"])
    plot = df.copy()
    if "partner_code" in plot.columns and "0" in set(plot["partner_code"].astype(str)):
        plot = plot[plot["partner_code"].astype(str) == "0"].copy()
    return (plot.groupby(["year", "hs_code", "hs_label"], as_index=False)["value_usd"]
                .sum())


def _comtrade_partner_scope(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty or "partner_code" not in df.columns:
        return pd.DataFrame(columns=["year", "partner_group", "hs_label", "value_usd"])
    plot = df[df["partner_code"].astype(str) != "0"].copy()
    if plot.empty:
        return pd.DataFrame(columns=["year", "partner_group", "hs_label", "value_usd"])
    return (plot.groupby(["year", "partner_group", "hs_label"], as_index=False)["value_usd"]
                .sum())


# =============================================================================
# Per-source headline generators
# =============================================================================

def _is_usd_indicator(indicator_label: str) -> bool:
    return "美元" in indicator_label or "USD" in indicator_label


def _fmt(value: float, indicator_label: str) -> str:
    """按指标语义格式化数值。USD 指标走中文阶梯（亿/千亿/万亿），其它两位小数。"""
    if _is_usd_indicator(indicator_label):
        return usd(value)
    return f"{value:.2f}"


def wb_headline(df: pd.DataFrame, indicator_label: str,
                meta: dict | None = None) -> list[str]:
    """Comparative bullets for a World Bank indicator over G20."""
    bullets = _sample_warning(meta)
    if df is None or df.empty:
        return bullets

    latest_year = int(df["year"].max())

    # Bullet 1 — China's rank inside G20.
    r = rank_within(df, "CHN", cohort=COHORT, year=latest_year)
    if r:
        rank, n, val = r
        gap = gap_to_median(df, "CHN", cohort=COHORT, year=latest_year)
        if gap is not None:
            med = gap["median"]
            bullets.append(
                f"📌 **{latest_year}** 年 **中国** 在 G20 中 **{indicator_label}** "
                f"排名 **第 {rank}/{n}**，值 **{_fmt(val, indicator_label)}**，"
                f"{ratio_to_median(val, med)}（中位 {_fmt(med, indicator_label)}）。"
            )

    # Bullet 2 — gap convergence vs USA over 5 years (or whatever window we have).
    if latest_year >= 2015:
        base = max(latest_year - 5, int(df["year"].min()))
        conv = gap_convergence(df, "CHN", "USA",
                                base_year=base, latest_year=latest_year)
        if conv:
            then_sign = "落后" if conv["then"] > 0 else "领先"
            now_sign = "落后" if conv["now"] > 0 else "领先"
            bullets.append(
                f"📐 {base}→{latest_year} 年，中国与美国差距从 "
                f"{then_sign} **{_fmt(abs(conv['then']), indicator_label)}** 变为 "
                f"{now_sign} **{_fmt(abs(conv['now']), indicator_label)}**"
                f"（**{conv['direction']}**）。"
            )

    # Bullet 3 — G20 leader.
    snap = latest_snapshot(df, cohort=COHORT, year=latest_year)
    if not snap.empty:
        top = snap.sort_values("value", ascending=False).iloc[0]
        bullets.append(
            f"🏆 G20 第一：**{_name(top['country'])}** "
            f"（{_fmt(top['value'], indicator_label)}）。"
        )
    return bullets


def comtrade_headline(df: pd.DataFrame, meta: dict | None = None) -> list[str]:
    bullets = _sample_warning(meta)
    df = _comtrade_category_scope(df)
    if df.empty:
        return bullets
    latest_year = int(df["year"].max())
    snap = df[df["year"] == latest_year].sort_values("value_usd", ascending=False)
    if snap.empty:
        return bullets

    top = snap.iloc[0]
    total_usd = snap["value_usd"].sum()
    share = top["value_usd"] / total_usd * 100
    bullets.append(
        f"📦 **{latest_year}** 年中国 {len(snap)} 个跨境电商相关品类出口合计 "
        f"**{usd(total_usd)}**；最大单品 **{top['hs_label']}** 贡献 "
        f"**{share:.1f}%**（{usd(top['value_usd'])}）。"
    )

    # Comparative bullet: structural change vs previous year.
    prev_year = latest_year - 1
    a = df[df["year"] == prev_year].set_index("hs_label")["value_usd"]
    b = df[df["year"] == latest_year].set_index("hs_label")["value_usd"]
    common = a.index.intersection(b.index)
    if len(common) >= 2:
        growth = ((b[common] - a[common]) / a[common] * 100).dropna()
        if not growth.empty:
            best, worst = growth.idxmax(), growth.idxmin()
            bullets.append(
                f"🔄 同比结构变化：**{best}** 增 **{growth[best]:+.1f}%**（最快），"
                f"**{worst}** 增 **{growth[worst]:+.1f}%**（最慢）。"
            )

    # Multi-year CAGR for the top category — only if real data has the depth.
    years = sorted(df["year"].unique())
    if len(years) >= 4 and not is_sample(meta):
        base_year = years[0]
        old = df[(df["year"] == base_year) & (df["hs_label"] == top["hs_label"])]["value_usd"]
        new = df[(df["year"] == latest_year) & (df["hs_label"] == top["hs_label"])]["value_usd"]
        if not old.empty and not new.empty and float(old.iloc[0]) > 0:
            n = latest_year - base_year
            cagr = ((float(new.iloc[0]) / float(old.iloc[0])) ** (1 / n) - 1) * 100
            bullets.append(
                f"📈 主力品类 **{top['hs_label']}** 在 {base_year}→{latest_year} 年间 "
                f"年化增长 **{cagr:+.1f}%**。"
            )
    return bullets


def comtrade_deep_metrics(df: pd.DataFrame) -> list[dict]:
    """Metric cards for the cross-border e-commerce demo page."""
    scoped = _comtrade_category_scope(df)
    if scoped.empty:
        return []
    latest_year = int(scoped["year"].max())
    latest = scoped[scoped["year"] == latest_year].sort_values("value_usd", ascending=False)
    if latest.empty:
        return []
    total = latest["value_usd"].sum()
    prev = scoped[scoped["year"] == latest_year - 1]["value_usd"].sum()
    yoy = (total - prev) / prev * 100 if prev else None
    top = latest.iloc[0]
    top3_share = latest.head(3)["value_usd"].sum() / total * 100 if total else 0

    metrics = [
        {
            "label": f"{latest_year} 样本品类出口",
            "value": usd(total),
            "delta": f"{yoy:+.1f}% YoY" if yoy is not None else "同比缺失",
            "caption": "按 World 合计口径，避免目的地重复相加",
        },
        {
            "label": "最大单品",
            "value": str(top["hs_label"]),
            "delta": f"{top['value_usd'] / total * 100:.1f}% 份额" if total else "",
            "caption": usd(float(top["value_usd"])),
        },
        {
            "label": "前三品类集中度",
            "value": f"{top3_share:.1f}%",
            "delta": "越高越集中",
            "caption": "判断出口是否依赖少数大品类",
        },
    ]

    partners = _comtrade_partner_scope(df)
    if not partners.empty:
        psnap = (partners[partners["year"] == latest_year]
                 .groupby("partner_group", as_index=False)["value_usd"].sum()
                 .sort_values("value_usd", ascending=False))
        if not psnap.empty:
            ptotal = psnap["value_usd"].sum()
            lead = psnap.iloc[0]
            metrics.append({
                "label": "最大目的地市场组",
                "value": str(lead["partner_group"]),
                "delta": f"{lead['value_usd'] / ptotal * 100:.1f}% 份额" if ptotal else "",
                "caption": "基于当前选中的非 World 目的地",
            })

    years = sorted(scoped["year"].unique())
    if len(years) >= 3:
        base_year = int(years[0])
        base = scoped[scoped["year"] == base_year].set_index("hs_label")["value_usd"]
        now = scoped[scoped["year"] == latest_year].set_index("hs_label")["value_usd"]
        common = base.index.intersection(now.index)
        growth = []
        for label in common:
            old, new = float(base[label]), float(now[label])
            if old > 0 and new > 0:
                cagr = ((new / old) ** (1 / max(latest_year - base_year, 1)) - 1) * 100
                growth.append((label, cagr))
        if growth:
            label, cagr = max(growth, key=lambda x: x[1])
            metrics.append({
                "label": "增长最快品类",
                "value": label,
                "delta": f"{cagr:+.1f}% CAGR",
                "caption": f"{base_year}→{latest_year}",
            })
    return metrics


def demo_takeaways(wb_dfs: dict[str, pd.DataFrame],
                   comtrade_df: pd.DataFrame,
                   customs_df: pd.DataFrame,
                   *,
                   oecd_digital_df: pd.DataFrame | None = None) -> list[dict]:
    """High-signal cards for the opening dashboard view."""
    cards: list[dict] = []

    scoped = _comtrade_category_scope(comtrade_df)
    if not scoped.empty:
        latest_year = int(scoped["year"].max())
        snap = scoped[scoped["year"] == latest_year].sort_values("value_usd", ascending=False)
        total = snap["value_usd"].sum()
        top = snap.iloc[0]
        cards.append({
            "title": "货物侧有规模",
            "value": usd(total),
            "body": f"{latest_year} 年样本跨境电商品类出口合计；最大单品是 {top['hs_label']}。",
        })

    partners = _comtrade_partner_scope(comtrade_df)
    if not partners.empty:
        latest_year = int(partners["year"].max())
        psnap = (partners[partners["year"] == latest_year]
                 .groupby("partner_group", as_index=False)["value_usd"].sum()
                 .sort_values("value_usd", ascending=False))
        if not psnap.empty:
            total = psnap["value_usd"].sum()
            lead = psnap.iloc[0]
            cards.append({
                "title": "流向不是单一市场",
                "value": str(lead["partner_group"]),
                "body": f"在当前目的地样本中占 {lead['value_usd'] / total * 100:.1f}%，适合用桑基图讲流向故事。",
            })

    digital_share = wb_dfs.get("BX.GSR.CCIS.ZS")
    if digital_share is not None and not digital_share.empty:
        latest_year = int(digital_share["year"].max())
        snap = digital_share[digital_share["year"] == latest_year]
        cn = snap[snap["country"] == "CHN"]
        if not cn.empty:
            med = snap["value"].median()
            val = float(cn["value"].iloc[0])
            direction = "高于" if val >= med else "低于"
            cards.append({
                "title": "服务侧看结构升级",
                "value": f"{val:.1f}%",
                "body": f"中国 ICT 服务出口占比{direction}样本中位 {abs((val - med) / med * 100) if med else 0:.1f}%。",
            })

    if customs_df is not None and not customs_df.empty:
        last = customs_df.iloc[-1]
        cards.append({
            "title": "月度贸易动能",
            "value": f"{last['balance_usd_100mn']:+.0f} 亿美元",
            "body": f"{last['date'].strftime('%Y-%m')} 中国月度贸易差额，是最新的宏观背景信号。",
        })

    if oecd_digital_df is not None and not oecd_digital_df.empty:
        dt2 = oecd_digital_df[oecd_digital_df["measure"] == "DT2"]
        if not dt2.empty and len(cards) < 4:
            latest_year = int(dt2["year"].max())
            snap = dt2[dt2["year"] == latest_year]
            top = snap.sort_values("value", ascending=False).iloc[0]
            cards.append({
                "title": "OECD 口径可互证",
                "value": f"{top['value']:.1f}%",
                "body": f"{latest_year} 年数字可交付服务出口占比领跑者为 {_name(top['country'])}。",
            })
    return cards[:4]


def customs_headline(df: pd.DataFrame, meta: dict | None = None) -> list[str]:
    bullets = _sample_warning(meta)
    if df is None or df.empty:
        return bullets

    last = df.iloc[-1]
    bullets.append(
        f"📅 最新月份 **{last['date'].strftime('%Y-%m')}** — "
        f"出口 **{usd(float(last['exports_usd_100mn']), unit_in='100mn_USD')}** · "
        f"进口 **{usd(float(last['imports_usd_100mn']), unit_in='100mn_USD')}** · "
        f"差额 **{usd_signed(float(last['balance_usd_100mn']), unit_in='100mn_USD')}**。"
    )

    if len(df) >= 13:
        yoy_exp = (last["exports_usd_100mn"] - df.iloc[-13]["exports_usd_100mn"]) / \
                  df.iloc[-13]["exports_usd_100mn"] * 100
        yoy_imp = (last["imports_usd_100mn"] - df.iloc[-13]["imports_usd_100mn"]) / \
                  df.iloc[-13]["imports_usd_100mn"] * 100
        bullets.append(
            f"📊 同比 — 出口 **{yoy_exp:+.1f}%**，进口 **{yoy_imp:+.1f}%**；"
            f"差额走势：{'扩大' if yoy_exp > yoy_imp else '收窄'}（出口涨速 "
            f"{'高于' if yoy_exp > yoy_imp else '低于'}进口）。"
        )

    if len(df) >= 12:
        rolling12 = df.tail(12)
        avg_balance = rolling12["balance_usd_100mn"].mean()
        cum_balance = rolling12["balance_usd_100mn"].sum()
        bullets.append(
            f"⏱️ 滚动 12 个月 — 平均月度差额 "
            f"**{usd_signed(float(avg_balance), unit_in='100mn_USD')}**，"
            f"全年累计 **{usd_signed(float(cum_balance), unit_in='100mn_USD')}**。"
        )
    return bullets


def oecd_digital_headline(df: pd.DataFrame, meta: dict | None = None) -> list[str]:
    """OECD digital-trade insights. China is rarely in the reporter set —
    we make that explicit rather than dropping silently."""
    bullets = _sample_warning(meta)
    if df is None or df.empty:
        return bullets

    dt1 = df[df["measure"] == "DT1"]
    if not dt1.empty:
        latest_year = int(dt1["year"].max())
        snap = dt1[dt1["year"] == latest_year].sort_values("value", ascending=False)
        if not snap.empty:
            top = snap.iloc[0]
            n = len(snap)
            bullets.append(
                f"🆕 **{latest_year}** 年 OECD 数字可交付服务出口榜首："
                f"**{_name(top['country'])}** "
                f"约 **{usd(float(top['value']), unit_in='USD_mn')}**（OECD 报告国 n={n}）。"
            )

    dt2 = df[df["measure"] == "DT2"]
    if not dt2.empty:
        latest_year = int(dt2["year"].max())
        snap = dt2[dt2["year"] == latest_year]
        if not snap.empty:
            med = snap["value"].median()
            top = snap.sort_values("value", ascending=False).iloc[0]
            bullets.append(
                f"📊 **{latest_year}** 年 OECD 报告国数字可交付服务出口占比 "
                f"中位 **{med:.1f}%**，领跑 **{_name(top['country'])} {top['value']:.1f}%**。"
            )
            # Honest disclosure about China's coverage.
            if "CHN" not in set(snap["country"]):
                bullets.append(
                    "ℹ️ 中国未被纳入 OECD 该年数字贸易统计口径 — 中国维度请见"
                    "「📈 数字服务贸易」与「🇨🇳 中国月度进出口」标签。"
                )
    return bullets


# =============================================================================
# Top KPI cards
# =============================================================================

def overview_kpis(wb_dfs: dict[str, pd.DataFrame],
                  comtrade_df: pd.DataFrame,
                  customs_df: pd.DataFrame,
                  *,
                  oecd_digital_df: pd.DataFrame | None = None,
                  oecd_batis_df: pd.DataFrame | None = None) -> list[dict]:
    kpis: list[dict] = []

    # KPI 1: China internet penetration with G20 rank.
    df = wb_dfs.get("IT.NET.USER.ZS")
    if df is not None and not df.empty:
        cn = df[df["country"] == "CHN"].sort_values("year")
        if len(cn) >= 2:
            latest_year = int(cn.iloc[-1]["year"])
            r = rank_within(df, "CHN", cohort=COHORT, year=latest_year)
            delta_pp = cn.iloc[-1]["value"] - cn.iloc[-2]["value"]
            rank_str = f"G20 第 {r[0]}/{r[1]}" if r else f"截至 {latest_year}"
            kpis.append({
                "label": "🌐 中国互联网普及率",
                "value": f"{cn.iloc[-1]['value']:.1f}%",
                "delta": f"{delta_pp:+.1f} pp YoY",
                "caption": rank_str,
            })

    # KPI 2: OECD digital exports — leader vs median.
    if oecd_digital_df is not None and not oecd_digital_df.empty:
        dt2 = oecd_digital_df[oecd_digital_df["measure"] == "DT2"]
        if not dt2.empty:
            latest_year = int(dt2["year"].max())
            snap = dt2[dt2["year"] == latest_year]
            if not snap.empty:
                med = snap["value"].mean()
                top = snap.sort_values("value", ascending=False).iloc[0]
                kpis.append({
                    "label": "🆕 数字服务出口占比",
                    "value": f"{med:.1f}%",
                    "delta": f"领跑 {_name(top['country'])} {top['value']:.1f}%",
                    "caption": f"{latest_year} · OECD 均值 (n={len(snap)})",
                })

    # KPI 3: cross-border e-commerce export incl. YoY.
    if comtrade_df is not None and not comtrade_df.empty:
        scoped = _comtrade_category_scope(comtrade_df)
        if not scoped.empty:
            latest_year = int(scoped["year"].max())
            total_usd = scoped[scoped["year"] == latest_year]["value_usd"].sum()
            prev_usd = scoped[scoped["year"] == latest_year - 1]["value_usd"].sum()
            yoy = (total_usd - prev_usd) / prev_usd * 100 if prev_usd else 0
            kpis.append({
                "label": "📦 跨境电商品类出口",
                "value": usd(total_usd),
                "delta": f"{yoy:+.1f}% YoY",
                "caption": f"{latest_year} · UN Comtrade",
            })

    # KPI 4: latest monthly trade balance with YoY delta.
    if customs_df is not None and not customs_df.empty:
        last = customs_df.iloc[-1]
        prev = customs_df.iloc[-13] if len(customs_df) >= 13 else customs_df.iloc[0]
        yoy_delta = last["balance_usd_100mn"] - prev["balance_usd_100mn"]
        kpis.append({
            "label": "⚖️ 中国月度贸易差额",
            "value": usd_signed(float(last["balance_usd_100mn"]), unit_in="100mn_USD"),
            "delta": f"较去年同月 {usd_signed(float(yoy_delta), unit_in='100mn_USD')}",
            "caption": f"{last['date'].strftime('%Y-%m')} · 海关",
        })

    return kpis
