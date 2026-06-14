"""Reusable comparators for the insights engine.

Every function takes a *cohort* explicitly — never silently averages "whatever
DataFrame was passed in". The cohort is what makes a rank meaningful.

All functions return None (or a sentinel dict) on missing data, so insights
bullets can be conditional instead of crashing.
"""
from __future__ import annotations

from typing import Iterable

import pandas as pd


def latest_snapshot(df: pd.DataFrame, *, cohort: Iterable[str] | None = None,
                    year: int | None = None) -> pd.DataFrame:
    """Return the most recent year's slice, optionally restricted to a cohort."""
    if df is None or df.empty:
        return pd.DataFrame()
    sub = df if cohort is None else df[df["country"].isin(list(cohort))]
    if sub.empty:
        return sub
    y = int(year) if year is not None else int(sub["year"].max())
    return sub[sub["year"] == y].copy()


def rank_within(df: pd.DataFrame, code: str, *, cohort: Iterable[str] | None = None,
                year: int | None = None, ascending: bool = False
                ) -> tuple[int, int, float] | None:
    """Rank a single country among its cohort for a year.

    Returns (rank, n, value) or None if the country is not in the cohort year.
    Uses method='min' so ties don't crash; uses len() not get_loc so duplicated
    indices don't break.
    """
    snap = latest_snapshot(df, cohort=cohort, year=year)
    if snap.empty or code not in set(snap["country"]):
        return None
    snap = snap.drop_duplicates("country", keep="first")
    ranks = snap["value"].rank(ascending=ascending, method="min")
    val = float(snap.loc[snap["country"] == code, "value"].iloc[0])
    rank = int(ranks[snap["country"] == code].iloc[0])
    return rank, len(snap), val


def gap_to_median(df: pd.DataFrame, code: str, *,
                  cohort: Iterable[str] | None = None,
                  year: int | None = None) -> dict | None:
    """How far is `code`'s value from the cohort median this year?

    Returns {value, median, gap, pct_diff, direction} or None.
    """
    snap = latest_snapshot(df, cohort=cohort, year=year)
    if snap.empty or code not in set(snap["country"]):
        return None
    snap = snap.drop_duplicates("country", keep="first")
    val = float(snap.loc[snap["country"] == code, "value"].iloc[0])
    med = float(snap["value"].median())
    gap = val - med
    pct = gap / med * 100 if med else 0.0
    return {
        "year": int(snap["year"].iloc[0]),
        "value": val, "median": med, "gap": gap, "pct_diff": pct,
        "direction": "above" if gap >= 0 else "below",
        "n": len(snap),
    }


def gap_convergence(df: pd.DataFrame, code: str, peer: str, *,
                    base_year: int, latest_year: int) -> dict | None:
    """Did `code` close or widen the gap to `peer` between base_year and latest_year?

    Returns {then, now, change, direction} or None.
    """
    if df is None or df.empty:
        return None
    snap_base = df[df["year"] == base_year]
    snap_now = df[df["year"] == latest_year]
    if snap_base.empty or snap_now.empty:
        return None
    try:
        a0 = float(snap_base.loc[snap_base["country"] == code, "value"].iloc[0])
        b0 = float(snap_base.loc[snap_base["country"] == peer, "value"].iloc[0])
        a1 = float(snap_now.loc[snap_now["country"] == code, "value"].iloc[0])
        b1 = float(snap_now.loc[snap_now["country"] == peer, "value"].iloc[0])
    except (IndexError, KeyError):
        return None
    gap_then = b0 - a0  # positive if peer leads (code is behind)
    gap_now = b1 - a1
    change = gap_now - gap_then
    # 4 cases × magnitude. We say it from `code`'s perspective:
    if abs(gap_then) < 1e-9 and abs(gap_now) < 1e-9:
        direction = "持平"
    elif gap_then > 0 and gap_now > 0:
        # code was behind, still behind
        direction = "差距收窄" if abs(gap_now) < abs(gap_then) else "差距扩大"
    elif gap_then < 0 and gap_now < 0:
        # code was leading, still leading
        direction = "领先扩大" if abs(gap_now) > abs(gap_then) else "领先收窄"
    elif gap_then > 0 and gap_now <= 0:
        direction = "从落后转为领先"
    elif gap_then <= 0 and gap_now > 0:
        direction = "从领先转为落后"
    else:
        direction = "持平"
    return {
        "then_year": base_year, "now_year": latest_year,
        "then": gap_then, "now": gap_now, "change": change,
        "direction": direction,
    }


def change_over_years(df: pd.DataFrame, code: str, *,
                      base_year: int, latest_year: int) -> dict | None:
    """Country's own value change between two years. Returns absolute + pct."""
    if df is None or df.empty:
        return None
    sub = df[df["country"] == code]
    a = sub[sub["year"] == base_year]["value"]
    b = sub[sub["year"] == latest_year]["value"]
    if a.empty or b.empty:
        return None
    a0, b0 = float(a.iloc[0]), float(b.iloc[0])
    delta = b0 - a0
    pct = delta / a0 * 100 if a0 else None
    return {
        "from": a0, "to": b0, "delta": delta, "pct": pct,
        "base_year": base_year, "latest_year": latest_year,
    }


def ordinal_cn(rank: int) -> str:
    """Render a rank as a Chinese-readable string: 1 -> '第 1', etc."""
    return f"第 {rank}"


def is_sample(meta: dict | None) -> bool:
    """Safe check for the sample-data flag attached to fetcher metadata."""
    if not meta:
        return False
    return bool(meta.get("is_sample"))
