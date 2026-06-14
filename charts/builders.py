"""Reusable Plotly chart builders."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots


def line_country_trend(df: pd.DataFrame, *, value_label: str, title: str,
                        baseline_df: pd.DataFrame | None = None,
                        baseline_label: str = "G20 中位数",
                        baseline_cohort: list[str] | None = None) -> go.Figure:
    """Multi-country line chart. When baseline_df is given, overlay the per-year
    median of the cohort (countries present in every year of the window)."""
    fig = px.line(
        df.sort_values(["country_name", "year"]),
        x="year", y="value", color="country_name", markers=True,
        labels={"value": value_label, "year": "年份", "country_name": "国家/地区"},
        title=title,
    )
    if baseline_df is not None and not baseline_df.empty:
        med = _baseline_year_median(baseline_df, cohort=baseline_cohort)
        if not med.empty:
            fig.add_trace(go.Scatter(
                x=med["year"], y=med["value"], mode="lines",
                name=baseline_label,
                line=dict(width=2.2, color="#486581", dash="dot"),
                hovertemplate=f"<b>{baseline_label}</b><br>%{{x}}: %{{y:.2f}}<extra></extra>",
            ))
    fig.update_layout(legend_title_text="", hovermode="x unified", height=460,
                      plot_bgcolor="white",
                      xaxis=dict(gridcolor="#ECEFF4"),
                      yaxis=dict(gridcolor="#ECEFF4"))
    return fig


def bar_latest_ranking(df: pd.DataFrame, *, value_label: str, title: str,
                       top: int = 10,
                       baseline_df: pd.DataFrame | None = None,
                       baseline_label: str = "G20 中位数") -> go.Figure:
    """Top-N bar of latest year. Optional baseline hline at cohort median."""
    latest_year = int(df["year"].max())
    snap = (df[df["year"] == latest_year]
              .sort_values("value", ascending=False)
              .head(top)
              .copy())
    # Compute baseline scalar (raw) BEFORE scaling so we can scale them together.
    baseline_raw = None
    if baseline_df is not None and not baseline_df.empty:
        bsnap = baseline_df[baseline_df["year"] == latest_year]["value"]
        if not bsnap.empty:
            baseline_raw = float(bsnap.median())

    combined = snap["value"].copy()
    if baseline_raw is not None:
        combined = pd.concat([combined, pd.Series([baseline_raw])], ignore_index=True)
    factor, display_label = _scale_factor(combined, value_label)
    snap["display"] = snap["value"] * factor
    baseline_scaled = baseline_raw * factor if baseline_raw is not None else None

    fig = px.bar(snap, x="country_name", y="display",
                 text=snap["display"].round(2),
                 labels={"display": display_label, "country_name": "国家/地区"},
                 title=f"{title}（{latest_year}）")
    fig.update_traces(textposition="outside")
    if baseline_scaled is not None:
        fig.add_hline(y=baseline_scaled, line_dash="dot", line_color="#486581",
                      annotation_text=f"{baseline_label} {baseline_scaled:,.1f}",
                      annotation_position="bottom right",
                      annotation_font_color="#486581",
                      annotation_yshift=-2)
    fig.update_layout(height=420, xaxis_tickangle=-25, plot_bgcolor="white",
                      yaxis=dict(gridcolor="#ECEFF4"))
    return fig


def _scale_factor(series: pd.Series, label: str) -> tuple[float, str]:
    """Decide a scale factor & adjusted label for a series. Pure — no side effects.
    The baseline must use the same factor as the bars or it floats off-axis.

    USD 指标走中文阶梯：亿 (>=1e8) → 万亿 (>=1.1e12 即 11000 亿)。"""
    if series.empty:
        return 1.0, label
    max_abs = series.abs().max()
    if "美元" not in label:
        return 1.0, label
    if "亿" in label or "万亿" in label:
        return 1.0, label  # 已经是友好单位
    # 已知 label 是裸"美元"。
    if max_abs >= 1.1e12:
        return 1.0 / 1e12, _usd_label(label, "万亿美元")
    if max_abs >= 1e8:
        return 1.0 / 1e8, _usd_label(label, "亿美元")
    return 1.0, label


def _usd_label(label: str, unit: str) -> str:
    if "(美元)" in label:
        return label.replace("(美元)", f"({unit})")
    return label.replace("美元", unit)


def _auto_scale(series: pd.Series, label: str) -> tuple[pd.Series, str]:
    """Back-compat wrapper used by other charts."""
    factor, new_label = _scale_factor(series, label)
    return series * factor, new_label


def _baseline_year_median(baseline_df: pd.DataFrame, cohort: list[str] | None = None
                           ) -> pd.DataFrame:
    """Per-year median over a *stable* cohort.

    Restrict to countries present in EVERY year of the window first — otherwise the
    median's denominator drifts year-to-year and the line tells a story about
    reporting lag, not about the indicator.
    """
    if baseline_df is None or baseline_df.empty:
        return pd.DataFrame(columns=["year", "value"])
    df = baseline_df.copy()
    if cohort is not None:
        df = df[df["country"].isin(cohort)]
    if df.empty:
        return pd.DataFrame(columns=["year", "value"])
    years = sorted(df["year"].unique())
    # Countries present in every year — the stable cohort.
    present = set(df.loc[df["year"] == years[0], "country"])
    for y in years[1:]:
        present &= set(df.loc[df["year"] == y, "country"])
    if not present:
        # Fall back to all-cohort median; better something than nothing.
        return (df.groupby("year")["value"].median().reset_index())
    stable = df[df["country"].isin(present)]
    return stable.groupby("year")["value"].median().reset_index()


def choropleth_world(df: pd.DataFrame, *, value_label: str, title: str) -> go.Figure:
    latest_year = int(df["year"].max())
    snap = df[df["year"] == latest_year]
    fig = px.choropleth(
        snap, locations="country", color="value",
        hover_name="country_name", color_continuous_scale="Blues",
        labels={"value": value_label},
        title=f"{title}（{latest_year}）",
    )
    fig.update_layout(height=460, geo=dict(showframe=False, projection_type="natural earth"))
    return fig


def hs_stacked_bar(df: pd.DataFrame) -> go.Figure:
    """China exports by HS heading over years (stacked bar, 亿美元)."""
    plot = _comtrade_category_scope(df)
    plot["value_yi"] = plot["value_usd"] / 1e8
    fig = px.bar(plot.sort_values(["year", "hs_label"]),
                 x="year", y="value_yi", color="hs_label",
                 labels={"value_yi": "出口额 (亿美元)", "year": "年份", "hs_label": "HS品类"},
                 title="中国跨境电商相关品类出口结构（UN Comtrade）")
    fig.update_layout(barmode="stack", height=460, legend_title_text="",
                      plot_bgcolor="white",
                      xaxis=dict(gridcolor="#ECEFF4"),
                      yaxis=dict(gridcolor="#ECEFF4"))
    return fig


def hs_time_machine_pies(df: pd.DataFrame, *, top: int = 7) -> go.Figure | None:
    """Two pies: earliest vs latest selected years for category structure."""
    plot = _comtrade_category_scope(df)
    if plot.empty or plot["year"].nunique() < 2:
        return None
    years = sorted(plot["year"].unique())
    base_year, latest_year = int(years[0]), int(years[-1])
    two = plot[plot["year"].isin([base_year, latest_year])].copy()
    leaders = (two.groupby("hs_label")["value_usd"].sum()
                 .sort_values(ascending=False)
                 .head(top)
                 .index)
    two["slice_label"] = two["hs_label"].where(two["hs_label"].isin(leaders), "其他")
    pie = (two.groupby(["year", "slice_label"], as_index=False)["value_usd"]
             .sum())

    fig = make_subplots(
        rows=1, cols=2,
        specs=[[{"type": "domain"}, {"type": "domain"}]],
        subplot_titles=[f"{base_year}", f"{latest_year}"],
    )
    colors = px.colors.qualitative.Set3
    for col, year in enumerate([base_year, latest_year], start=1):
        snap = pie[pie["year"] == year].sort_values("value_usd", ascending=False)
        fig.add_trace(go.Pie(
            labels=snap["slice_label"],
            values=snap["value_usd"] / 1e8,
            hole=0.42,
            sort=False,
            marker=dict(colors=colors),
            textinfo="label+percent",
            hovertemplate="<b>%{label}</b><br>%{value:,.0f} 亿美元<extra></extra>",
        ), row=1, col=col)
    fig.update_layout(
        title=f"结构时间机器：跨境电商品类从 {base_year} 到 {latest_year} 怎么变",
        height=480,
        margin=dict(t=70, l=10, r=10, b=10),
        showlegend=False,
    )
    return fig


def comtrade_partner_sankey(df: pd.DataFrame, *, year: int | None = None,
                            top_hs: int = 8) -> go.Figure | None:
    """China export flow: China -> HS categories -> destination groups."""
    if df.empty or "partner_code" not in df.columns:
        return None
    plot = df[df["partner_code"].astype(str) != "0"].copy()
    if plot.empty:
        return None
    year = int(year or plot["year"].max())
    snap = plot[plot["year"] == year].copy()
    if snap.empty:
        return None
    top_labels = (snap.groupby("hs_label")["value_usd"].sum()
                    .sort_values(ascending=False)
                    .head(top_hs)
                    .index)
    snap = snap[snap["hs_label"].isin(top_labels)]
    flows = (snap.groupby(["hs_label", "partner_group"], as_index=False)["value_usd"]
               .sum())
    if flows.empty:
        return None

    hs_labels = list(flows.groupby("hs_label")["value_usd"].sum()
                          .sort_values(ascending=False).index)
    partner_labels = list(flows.groupby("partner_group")["value_usd"].sum()
                               .sort_values(ascending=False).index)
    labels = ["中国出口"] + hs_labels + partner_labels
    idx = {label: i for i, label in enumerate(labels)}

    source: list[int] = []
    target: list[int] = []
    value: list[float] = []
    for hs in hs_labels:
        total = flows.loc[flows["hs_label"] == hs, "value_usd"].sum() / 1e8
        source.append(idx["中国出口"])
        target.append(idx[hs])
        value.append(total)
    for row in flows.itertuples(index=False):
        source.append(idx[row.hs_label])
        target.append(idx[row.partner_group])
        value.append(row.value_usd / 1e8)

    fig = go.Figure(go.Sankey(
        arrangement="snap",
        node=dict(
            label=labels,
            pad=16,
            thickness=18,
            line=dict(color="#D9E2EC", width=0.7),
            color=["#0B5FFF"] + ["#5AC8FA"] * len(hs_labels) + ["#FFB000"] * len(partner_labels),
        ),
        link=dict(
            source=source,
            target=target,
            value=value,
            color="rgba(72,101,129,0.28)",
            hovertemplate="%{source.label} → %{target.label}<br>%{value:,.0f} 亿美元<extra></extra>",
        ),
    ))
    fig.update_layout(
        title=f"中国跨境电商品类出口流向（{year}，前 {len(hs_labels)} 品类）",
        height=560,
        margin=dict(t=60, l=10, r=10, b=10),
        font=dict(size=12),
    )
    return fig


def comtrade_partner_share_bars(df: pd.DataFrame, *, year: int | None = None) -> go.Figure | None:
    """Latest destination-market mix across selected non-world partners."""
    if df.empty or "partner_code" not in df.columns:
        return None
    plot = df[df["partner_code"].astype(str) != "0"].copy()
    if plot.empty:
        return None
    year = int(year or plot["year"].max())
    snap = plot[plot["year"] == year].copy()
    if snap.empty:
        return None
    agg = (snap.groupby("partner_group", as_index=False)["value_usd"]
              .sum()
              .sort_values("value_usd", ascending=True))
    total = agg["value_usd"].sum()
    if total <= 0:
        return None
    agg["share"] = agg["value_usd"] / total * 100
    agg["value_yi"] = agg["value_usd"] / 1e8
    fig = px.bar(
        agg, x="value_yi", y="partner_group", orientation="h",
        text=agg["share"].map(lambda x: f"{x:.1f}%"),
        color="share", color_continuous_scale="Tealgrn",
        labels={"value_yi": "出口额 (亿美元)", "partner_group": "目的地市场组", "share": "份额 (%)"},
        title=f"目的地市场份额：哪些市场承接中国跨境电商品类出口（{year}）",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(height=360, plot_bgcolor="white", coloraxis_showscale=False,
                      margin=dict(t=60, l=10, r=50, b=20),
                      xaxis=dict(gridcolor="#ECEFF4"))
    return fig


def comtrade_market_heatmap(df: pd.DataFrame, *, year: int | None = None,
                            top_hs: int = 10) -> go.Figure | None:
    """Heatmap: destination groups x HS categories for the latest selected year."""
    if df.empty or "partner_code" not in df.columns:
        return None
    plot = df[df["partner_code"].astype(str) != "0"].copy()
    if plot.empty:
        return None
    year = int(year or plot["year"].max())
    snap = plot[plot["year"] == year].copy()
    if snap.empty:
        return None
    top_labels = (snap.groupby("hs_label")["value_usd"].sum()
                    .sort_values(ascending=False)
                    .head(top_hs)
                    .index)
    snap = snap[snap["hs_label"].isin(top_labels)]
    matrix = (snap.assign(value_yi=lambda d: d["value_usd"] / 1e8)
                  .pivot_table(index="partner_group", columns="hs_label",
                               values="value_yi", aggfunc="sum", fill_value=0))
    if matrix.empty:
        return None
    matrix = matrix.loc[matrix.sum(axis=1).sort_values(ascending=False).index]
    matrix = matrix[matrix.sum(axis=0).sort_values(ascending=False).index]
    fig = px.imshow(
        matrix,
        text_auto=".0f",
        aspect="auto",
        color_continuous_scale="YlGnBu",
        labels=dict(x="HS 品类", y="目的地市场组", color="亿美元"),
        title=f"品类 × 市场热力图：出口优势集中在哪里（{year}）",
    )
    fig.update_layout(height=440, margin=dict(t=60, l=10, r=10, b=10),
                      xaxis_tickangle=-25)
    return fig


def comtrade_growth_quadrant(df: pd.DataFrame, *, top: int = 12) -> go.Figure | None:
    """Category growth vs latest share across the selected year window."""
    plot = _comtrade_category_scope(df)
    if plot.empty or plot["year"].nunique() < 2:
        return None
    years = sorted(plot["year"].unique())
    base_year, latest_year = int(years[0]), int(years[-1])
    base = (plot[plot["year"] == base_year]
            .set_index("hs_label")["value_usd"])
    latest = (plot[plot["year"] == latest_year]
              .set_index("hs_label")["value_usd"])
    common = base.index.intersection(latest.index)
    if len(common) < 2:
        return None
    n_years = max(latest_year - base_year, 1)
    story = pd.DataFrame({
        "hs_label": common,
        "base": base[common].values,
        "latest": latest[common].values,
    })
    story = story[(story["base"] > 0) & (story["latest"] > 0)].copy()
    if story.empty:
        return None
    story["cagr"] = ((story["latest"] / story["base"]) ** (1 / n_years) - 1) * 100
    story["share"] = story["latest"] / story["latest"].sum() * 100
    story["latest_yi"] = story["latest"] / 1e8
    story = story.sort_values("latest", ascending=False).head(top)
    x_med = story["share"].median()
    y_med = story["cagr"].median()
    fig = px.scatter(
        story, x="share", y="cagr", size="latest_yi", text="hs_label",
        color="cagr", color_continuous_scale="RdYlGn",
        labels={"share": "最新份额 (%)", "cagr": "年化增长 (%)", "latest_yi": "最新出口额 (亿美元)"},
        title=f"增长 × 份额：哪些品类是主力，哪些正在加速（{base_year}→{latest_year}）",
        size_max=46,
    )
    fig.update_traces(textposition="top center", textfont=dict(size=10))
    fig.add_vline(x=x_med, line_dash="dot", line_color="#9FB3C8",
                  annotation_text=f"份额中位 {x_med:.1f}%", annotation_position="top")
    fig.add_hline(y=y_med, line_dash="dot", line_color="#9FB3C8",
                  annotation_text=f"增速中位 {y_med:.1f}%", annotation_position="right")
    fig.update_layout(height=460, plot_bgcolor="white", coloraxis_showscale=False,
                      xaxis=dict(gridcolor="#ECEFF4"),
                      yaxis=dict(gridcolor="#ECEFF4", ticksuffix="%"))
    return fig


def _comtrade_category_scope(df: pd.DataFrame) -> pd.DataFrame:
    """Use World total when present; otherwise aggregate selected partners."""
    if df.empty:
        return pd.DataFrame(columns=["year", "hs_code", "hs_label", "value_usd"])
    plot = df.copy()
    if "partner_code" in plot.columns and "0" in set(plot["partner_code"].astype(str)):
        plot = plot[plot["partner_code"].astype(str) == "0"].copy()
    return (plot.groupby(["year", "hs_code", "hs_label"], as_index=False)["value_usd"]
                .sum())


def china_trade_area(df: pd.DataFrame) -> go.Figure:
    plot = df.copy()
    # When the rolling totals reach trillions of USD (= 10000+ 亿美元), switch axis
    # to "万亿美元" so the audience does not see "12,000 亿".
    abs_max = max(plot[["exports_usd_100mn", "imports_usd_100mn",
                        "balance_usd_100mn"]].abs().max().max(), 1.0)
    if abs_max >= 10000:
        plot["exports"] = plot["exports_usd_100mn"] / 10000
        plot["imports"] = plot["imports_usd_100mn"] / 10000
        plot["balance"] = plot["balance_usd_100mn"] / 10000
        axis_unit = "万亿美元"
    else:
        plot["exports"] = plot["exports_usd_100mn"]
        plot["imports"] = plot["imports_usd_100mn"]
        plot["balance"] = plot["balance_usd_100mn"]
        axis_unit = "亿美元"

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=plot["date"], y=plot["exports"],
                             mode="lines", name="出口", fill="tozeroy",
                             line=dict(color="#1f77b4"),
                             hovertemplate="%{x|%Y-%m}<br>出口 %{y:.2f} " + axis_unit + "<extra></extra>"))
    fig.add_trace(go.Scatter(x=plot["date"], y=plot["imports"],
                             mode="lines", name="进口", fill="tozeroy",
                             line=dict(color="#ff7f0e"),
                             hovertemplate="%{x|%Y-%m}<br>进口 %{y:.2f} " + axis_unit + "<extra></extra>"))
    fig.add_trace(go.Scatter(x=plot["date"], y=plot["balance"],
                             mode="lines", name="贸易差额",
                             line=dict(color="#2ca02c", dash="dot"),
                             hovertemplate="%{x|%Y-%m}<br>差额 %{y:+.2f} " + axis_unit + "<extra></extra>"))
    fig.update_layout(title=f"中国月度进出口与贸易差额（{axis_unit}）",
                      xaxis_title="月份", yaxis_title=axis_unit,
                      height=460, hovermode="x unified",
                      plot_bgcolor="white",
                      xaxis=dict(gridcolor="#ECEFF4"),
                      yaxis=dict(gridcolor="#ECEFF4"))
    return fig


# ============================================================================
# Story charts — designed to make a single point obvious at a glance.
# ============================================================================

def bubble_digital_landscape(internet: pd.DataFrame,
                              digital_share: pd.DataFrame,
                              services_export: pd.DataFrame) -> go.Figure | None:
    """One-look story: 数字基础设施 (X) × 数字贸易表现 (Y) × 经济规模 (size).

    internet:        WB IT.NET.USER.ZS  (互联网普及率 %)
    digital_share:   WB BX.GSR.CCIS.ZS  (ICT 服务出口占比 %)
    services_export: WB BX.GSR.NFSV.CD  (商业服务出口 USD)

    Each input must have columns: country, country_name, year, value.
    """
    if internet.empty or digital_share.empty or services_export.empty:
        return None
    # Latest year where all three series have data per country.
    merged = (internet.rename(columns={"value": "internet"})
              .merge(digital_share.rename(columns={"value": "digital_share"}),
                     on=["country", "country_name", "year"])
              .merge(services_export.rename(columns={"value": "svc_export"}),
                     on=["country", "country_name", "year"]))
    if merged.empty:
        return None
    latest_year = int(merged["year"].max())
    snap = merged[merged["year"] == latest_year].copy()
    snap["svc_export_yi"] = snap["svc_export"] / 1e8

    fig = px.scatter(
        snap, x="internet", y="digital_share",
        size="svc_export_yi", color="digital_share",
        hover_name="country_name", text="country_name",
        size_max=55, color_continuous_scale="Tealgrn",
        labels={
            "internet": "互联网普及率 (%)",
            "digital_share": "ICT 服务出口占比 (%)",
            "svc_export_yi": "服务出口规模 (亿美元)",
        },
        title=f"全球数字贸易格局 · {latest_year} — "
              f"数字基础设施 × 数字服务出口占比 × 服务出口规模",
    )
    fig.update_traces(textposition="top center",
                      textfont=dict(size=10, color="#102A43"))
    fig.update_layout(height=560, coloraxis_showscale=False,
                      xaxis=dict(gridcolor="#ECEFF4"),
                      yaxis=dict(gridcolor="#ECEFF4"),
                      plot_bgcolor="white")

    # Reference lines = median of the snapshot — splits the chart into 4 quadrants
    # so the audience immediately sees "高/低数字化 × 强/弱数字贸易表现".
    x_med = snap["internet"].median()
    y_med = snap["digital_share"].median()
    fig.add_hline(y=y_med, line_dash="dot", line_color="#9FB3C8",
                  annotation_text=f"中位 {y_med:.1f}%",
                  annotation_position="top left")
    fig.add_vline(x=x_med, line_dash="dot", line_color="#9FB3C8",
                  annotation_text=f"中位 {x_med:.1f}%",
                  annotation_position="top right")
    return fig


def treemap_global_share(df: pd.DataFrame, *, value_label: str,
                          title: str, top: int = 20) -> go.Figure | None:
    """Treemap of latest-year value — instantly shows who dominates."""
    if df.empty:
        return None
    latest_year = int(df["year"].max())
    snap = (df[df["year"] == latest_year]
            .sort_values("value", ascending=False)
            .head(top)
            .copy())
    if snap.empty:
        return None
    from transform.formatters import usd
    # value_label is e.g. "商业服务出口 (美元)". Compute a friendly Chinese
    # string per row so the treemap text shows e.g. "美国 1.15 万亿美元 25%".
    is_usd = "美元" in value_label or "USD" in value_label
    snap["nice_value"] = snap["value"].apply(
        lambda v: usd(float(v)) if is_usd else f"{v:.2f}"
    )
    total = snap["value"].sum()
    snap["share"] = snap["value"] / total * 100
    snap["text"] = snap.apply(
        lambda r: f"<b>{r['country_name']}</b><br>{r['nice_value']}<br>{r['share']:.1f}%",
        axis=1,
    )
    fig = px.treemap(
        snap, path=[px.Constant("全球"), "country_name"],
        values="value", color="value",
        color_continuous_scale="Blues",
        custom_data=["nice_value", "share"],
        title=f"{title} · 全球格局（{latest_year}，前 {len(snap)} 国）",
    )
    fig.update_traces(
        text=snap["text"].tolist(),
        texttemplate="%{text}",
        hovertemplate="<b>%{label}</b><br>"
                      "%{customdata[0]}<br>"
                      "占前 N 国比重: %{customdata[1]:.1f}%<extra></extra>",
    )
    fig.update_layout(height=480, margin=dict(t=60, l=10, r=10, b=10),
                      coloraxis_showscale=False)
    return fig


def animated_choropleth(df: pd.DataFrame, *, value_label: str,
                         title: str) -> go.Figure | None:
    """Year-by-year animated map — 'press play' to see the story evolve."""
    if df.empty:
        return None
    plot = df.sort_values("year").copy()
    plot["year_label"] = plot["year"].astype(int).astype(str)
    vmax = plot["value"].quantile(0.95)  # clip extreme outliers for readable color
    fig = px.choropleth(
        plot, locations="country", color="value",
        hover_name="country_name", animation_frame="year_label",
        color_continuous_scale="Blues", range_color=(0, vmax),
        labels={"value": value_label, "year_label": "年份"},
        title=f"{title} · 年度演变（按 ▶ 播放）",
    )
    fig.update_layout(
        height=520,
        geo=dict(showframe=False, projection_type="natural earth",
                 showcoastlines=True, coastlinecolor="#D9E2EC"),
        margin=dict(t=60, l=10, r=10, b=10),
    )
    return fig


def china_vs_benchmark(df: pd.DataFrame, *, value_label: str,
                       title: str, focus_iso: str = "CHN") -> go.Figure | None:
    """China line vs OECD median + 4 peers — turns 'a trend' into 'a comparison'."""
    if df.empty:
        return None
    plot = df.copy()
    peers = ["USA", "DEU", "JPN", "KOR"]
    fig = go.Figure()
    # Faint peer lines
    for iso in peers:
        sub = plot[plot["country"] == iso].sort_values("year")
        if not sub.empty:
            fig.add_trace(go.Scatter(
                x=sub["year"], y=sub["value"], mode="lines",
                name=sub["country_name"].iloc[0],
                line=dict(width=1.4, color="#9FB3C8"),
                opacity=0.7,
            ))
    # OECD-wide median line
    med = (plot.groupby("year")["value"].median()
             .reset_index().sort_values("year"))
    fig.add_trace(go.Scatter(
        x=med["year"], y=med["value"], mode="lines",
        name="样本国中位数", line=dict(width=2.2, color="#486581", dash="dot"),
    ))
    # Focus country — bold
    cn = plot[plot["country"] == focus_iso].sort_values("year")
    if not cn.empty:
        fig.add_trace(go.Scatter(
            x=cn["year"], y=cn["value"], mode="lines+markers",
            name=cn["country_name"].iloc[0],
            line=dict(width=3.5, color="#0B5FFF"),
            marker=dict(size=8),
        ))
    fig.update_layout(
        title=title,
        height=440, hovermode="x unified", plot_bgcolor="white",
        xaxis=dict(title="年份", gridcolor="#ECEFF4"),
        yaxis=dict(title=value_label, gridcolor="#ECEFF4"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    return fig
