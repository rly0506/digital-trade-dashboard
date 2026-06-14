"""OECD SDMX fetchers - the most up-to-date authoritative source for digital trade.

Two dataflows are used:
- DF_DIGITAL_TRADE : OECD's purpose-built digital trade dataset (annual, 2018-).
- DF_BATIS         : Balanced trade in services by partner (annual, often 1 year fresher than World Bank).
"""
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from io import StringIO
from typing import Iterable

import pandas as pd
import requests

from config import CACHE_DIR, COUNTRY_NAMES_CN, FOCUS_COUNTRIES, SEED_DIR

log = logging.getLogger(__name__)

BASE = "https://sdmx.oecd.org/public/rest/data"
HEADERS = {"Accept": "application/vnd.sdmx.data+csv; charset=utf-8; version=2"}

SOURCE_DIGITAL = {
    "name": "OECD Digital Trade Statistics",
    "url": "https://www.oecd.org/sti/ieconomy/measuring-digital-trade.htm",
    "label": "OECD 数字贸易",
}
SOURCE_BATIS = {
    "name": "OECD BATIS — Balanced Trade in Services",
    "url": "https://www.oecd.org/sdd/its/balanced-trade-in-services.htm",
    "label": "OECD BATIS 服务贸易",
}

# Measure codes inside DF_DIGITAL_TRADE — the most useful five.
DIGITAL_MEASURES = {
    "DT1": "数字可交付服务出口（百万美元）",
    "DT2": "数字可交付服务出口占比（%）",
    "DOT1": "数字订购贸易出口（百万美元）",
    "DOT2": "数字订购贸易出口占比（%）",
}


def fetch_digital_trade(start: int = 2018) -> tuple[pd.DataFrame, dict]:
    """OECD DSD_DIGITAL_TRADE — digital deliverable + digitally ordered trade."""
    cache = CACHE_DIR / f"oecd_digital_trade_{start}.parquet"
    if cache.exists():
        try:
            df = pd.read_parquet(cache)
            return df, _meta(df, cache, SOURCE_DIGITAL, status="cache")
        except Exception:
            cache.unlink(missing_ok=True)

    url = (f"{BASE}/OECD.STI.DEP,DSD_DIGITAL_TRADE@DF_DIGITAL_TRADE/all"
           f"?startPeriod={start}&format=csv")
    try:
        resp = _get_with_retry(url, timeout=90)
        raw = pd.read_csv(StringIO(resp.text))
        df = _normalize_digital(raw)
        if not df.empty:
            df.to_parquet(cache, index=False)
            return df, _meta(df, cache, SOURCE_DIGITAL, status="live")
        log.warning("OECD digital trade returned no rows.")
        return df, _meta(df, None, SOURCE_DIGITAL, status="no_data")
    except Exception as exc:
        error_reason = str(exc)
        log.warning("OECD digital trade fetch failed: %s", exc)

    # Seed fallback before random sample.
    seed = SEED_DIR / "oecd_digital_trade_2018.parquet"
    if seed.exists():
        try:
            df = pd.read_parquet(seed)
            return df, _meta(df, seed, SOURCE_DIGITAL, status="seed",
                             error_reason=error_reason)
        except Exception as e2:
            log.warning("OECD digital seed read failed: %s", e2)

    df = _sample_digital()
    return df, _meta(df, None, SOURCE_DIGITAL, status="sample",
                     error_reason=error_reason)


def fetch_services_bilateral(countries: Iterable[str] | None = None,
                             start: int = 2015) -> tuple[pd.DataFrame, dict]:
    """OECD BATIS — services exports/imports vs World, annual.

    Note: country coverage is OECD members + key partners. China appears as 'CHN'.
    """
    countries = list(countries or FOCUS_COUNTRIES.keys())
    cache = CACHE_DIR / f"oecd_batis_{start}.parquet"
    if cache.exists():
        try:
            df = pd.read_parquet(cache)
            return df, _meta(df, cache, SOURCE_BATIS, status="cache")
        except Exception:
            cache.unlink(missing_ok=True)

    iso_filter = "+".join(countries)
    # BATIS dims: REF_AREA.COUNTERPART_AREA.TRADE_FLOW.PRODUCT_TYPE.SERVICE.FREQ.UNIT_MEASURE.ADJUSTMENT
    # COUNTERPART_AREA=W is "World total" in this dataflow. Leave other dims wildcard
    # so we don't get filtered into an empty cube.
    url = (f"{BASE}/OECD.SDD.TPS,DSD_BATIS@DF_BATIS/{iso_filter}.W......?"
           f"startPeriod={start}&format=csv")
    try:
        resp = _get_with_retry(url, timeout=120)
        raw = pd.read_csv(StringIO(resp.text))
        df = _normalize_batis(raw)
        if not df.empty:
            df.to_parquet(cache, index=False)
            return df, _meta(df, cache, SOURCE_BATIS, status="live")
        log.warning("OECD BATIS returned no rows.")
        return df, _meta(df, None, SOURCE_BATIS, status="no_data")
    except Exception as exc:
        error_reason = str(exc)
        log.warning("OECD BATIS fetch failed: %s", exc)

    seed = SEED_DIR / "oecd_batis_2015.parquet"
    if seed.exists():
        try:
            df = pd.read_parquet(seed)
            return df, _meta(df, seed, SOURCE_BATIS, status="seed",
                             error_reason=error_reason)
        except Exception as e2:
            log.warning("OECD BATIS seed read failed: %s", e2)

    df = _sample_batis()
    return df, _meta(df, None, SOURCE_BATIS, status="sample",
                     error_reason=error_reason)


# ----------------- helpers -----------------

def _normalize_digital(raw: pd.DataFrame) -> pd.DataFrame:
    if raw is None or raw.empty:
        return pd.DataFrame()
    df = raw.rename(columns={"REF_AREA": "country", "MEASURE": "measure",
                             "TIME_PERIOD": "year", "OBS_VALUE": "value",
                             "UNIT_MEASURE": "unit"}).copy()
    # Keep only the measures we care about.
    df = df[df["measure"].isin(DIGITAL_MEASURES.keys())]
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["year", "value"])
    df["measure_label"] = df["measure"].map(DIGITAL_MEASURES)
    df["country_name"] = df["country"].map(COUNTRY_NAMES_CN).fillna(df["country"])
    return df[["country", "country_name", "year", "measure", "measure_label",
               "unit", "value"]].reset_index(drop=True)


def _normalize_batis(raw: pd.DataFrame) -> pd.DataFrame:
    if raw is None or raw.empty:
        return pd.DataFrame()
    df = raw.rename(columns={"REF_AREA": "country", "TRADE_FLOW": "flow",
                             "TIME_PERIOD": "year", "OBS_VALUE": "value"}).copy()
    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["year", "value"])
    # X=exports, M=imports
    if "flow" in df.columns:
        df = df[df["flow"].isin(["X", "M"])]
    # Filter to total services + annual + balanced view to avoid double counting.
    if "SERVICE" in df.columns:
        df = df[df["SERVICE"] == "SA"]
    if "FREQ" in df.columns:
        df = df[df["FREQ"] == "A"]
    if "ADJUSTMENT" in df.columns and "B" in df["ADJUSTMENT"].unique():
        df = df[df["ADJUSTMENT"] == "B"]
    # In case multiple unit/methodology rows survive, aggregate to one value.
    df = (df.groupby(["country", "flow", "year"], as_index=False)["value"]
            .max())
    df["flow_label"] = df["flow"].map({"X": "出口", "M": "进口"})
    df["country_name"] = df["country"].map(COUNTRY_NAMES_CN).fillna(df["country"])
    return df


def _get_with_retry(url: str, *, timeout: int) -> requests.Response:
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            resp = requests.get(url, timeout=timeout, headers=HEADERS)
            resp.raise_for_status()
            return resp
        except Exception as exc:
            last_error = exc
            if attempt == 0:
                time.sleep(1.5)
    assert last_error is not None
    raise last_error


def _meta(df: pd.DataFrame, cache_path, source: dict, *, status: str,
          error_reason: str | None = None) -> dict:
    fetched_at = (datetime.fromtimestamp(cache_path.stat().st_mtime, tz=timezone.utc)
                  if cache_path and cache_path.exists() else datetime.now(tz=timezone.utc))
    return {
        "source": source,
        "status": status,
        "is_sample": status == "sample",
        "error_reason": error_reason,
        "cache_path": str(cache_path) if cache_path else None,
        "fetched_at": fetched_at,
        "rows": len(df),
        "year_min": int(df["year"].min()) if not df.empty and "year" in df.columns else None,
        "year_max": int(df["year"].max()) if not df.empty and "year" in df.columns else None,
    }


def _sample_digital() -> pd.DataFrame:
    import numpy as np
    rng = np.random.default_rng(2026)
    rows = []
    for iso, name in FOCUS_COUNTRIES.items():
        for code, label in DIGITAL_MEASURES.items():
            base = rng.uniform(40, 200) if "占比" not in label else rng.uniform(15, 45)
            for i, year in enumerate(range(2018, 2024)):
                val = base * (1 + rng.uniform(0.02, 0.10)) ** i
                rows.append({"country": iso, "country_name": name, "year": year,
                             "measure": code, "measure_label": label,
                             "unit": "PCT" if "占比" in label else "USD_MN",
                             "value": round(val, 2)})
    return pd.DataFrame(rows)


def _sample_batis() -> pd.DataFrame:
    import numpy as np
    rng = np.random.default_rng(11)
    rows = []
    for iso, name in FOCUS_COUNTRIES.items():
        for flow, fl in [("X", "出口"), ("M", "进口")]:
            base = rng.uniform(80, 600)
            for i, year in enumerate(range(2015, 2025)):
                rows.append({"country": iso, "country_name": name, "year": year,
                             "flow": flow, "flow_label": fl,
                             "value": round(base * (1.05 + rng.uniform(-0.02, 0.06)) ** i * 1e9, 1)})
    return pd.DataFrame(rows)
