"""World Bank fetcher via wbgapi. Returns (DataFrame, meta_dict)."""
from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Iterable

import pandas as pd
import wbgapi as wb

from config import CACHE_DIR, COUNTRY_NAMES_CN, FOCUS_COUNTRIES, G20_COUNTRIES, SEED_DIR, WB_INDICATORS

log = logging.getLogger(__name__)

SOURCE = {
    "name": "World Bank Open Data",
    "url": "https://data.worldbank.org/",
    "label": "世界银行",
}


def fetch_indicator(indicator: str, countries: Iterable[str] | None = None,
                    start: int = 2010, end: int = 2024
                    ) -> tuple[pd.DataFrame, dict]:
    # G20 is the default baseline cohort so 'sample median' overlays are honest.
    countries = list(countries or G20_COUNTRIES)
    cache = CACHE_DIR / f"wb_{indicator}_g20_{start}_{end}.parquet"
    meta_base = {"source": SOURCE, "indicator": indicator,
                 "label": WB_INDICATORS.get(indicator, indicator)}

    if cache.exists():
        try:
            df = pd.read_parquet(cache)
            return df, _meta(df, cache, status="cache", **meta_base)
        except Exception:
            cache.unlink(missing_ok=True)

    last_error: Exception | None = None
    try:
        for attempt in range(2):
            try:
                raw = wb.data.DataFrame(indicator, countries, time=range(start, end + 1),
                                        labels=False, skipBlanks=False)
                break
            except Exception as exc:
                last_error = exc
                if attempt == 0:
                    time.sleep(1.5)
                else:
                    raise
        df = (raw.reset_index()
                 .melt(id_vars="economy", var_name="year", value_name="value")
                 .rename(columns={"economy": "country"}))
        df["year"] = df["year"].str.replace("YR", "").astype(int)
        df["indicator"] = indicator
        df["country_name"] = df["country"].map(COUNTRY_NAMES_CN).fillna(df["country"])
        df = df.dropna(subset=["value"])
        if df.empty:
            return df, _meta(df, None, status="no_data", **meta_base)
        df.to_parquet(cache, index=False)
        return df, _meta(df, cache, status="live", **meta_base)
    except Exception as exc:
        last_error = exc
        log.warning("World Bank fetch failed for %s: %s — trying seed fallback.", indicator, exc)
        # Seed file uses underscored indicator name (e.g. wb_BX_GSR_CCIS_ZS.parquet)
        seed = SEED_DIR / f"wb_{indicator.replace('.', '_')}.parquet"
        if seed.exists():
            try:
                df = pd.read_parquet(seed)
                return df, _meta(df, seed, status="seed",
                                 error_reason=str(last_error)[:200], **meta_base)
            except Exception as e2:
                log.warning("seed read failed: %s", e2)
        df = _sample(indicator)
        return df, _meta(df, None, status="sample",
                         error_reason=str(last_error)[:200], **meta_base)


def _meta(df: pd.DataFrame, cache_path, *, status: str,
          error_reason: str | None = None, **kw) -> dict:
    fetched_at = (datetime.fromtimestamp(cache_path.stat().st_mtime, tz=timezone.utc)
                  if cache_path and cache_path.exists() else datetime.now(tz=timezone.utc))
    return {
        **kw,
        "status": status,
        "is_sample": status == "sample",
        "error_reason": error_reason,
        "cache_path": str(cache_path) if cache_path else None,
        "fetched_at": fetched_at,
        "rows": len(df),
        "year_min": int(df["year"].min()) if not df.empty else None,
        "year_max": int(df["year"].max()) if not df.empty else None,
    }


def _sample(indicator: str) -> pd.DataFrame:
    import numpy as np
    rng = np.random.default_rng(abs(hash(indicator)) % (2**32))
    rows = []
    for iso in G20_COUNTRIES:
        name = COUNTRY_NAMES_CN.get(iso, iso)
        base = rng.uniform(20, 80)
        for year in range(2014, 2025):
            value = base + (year - 2014) * rng.uniform(0.5, 3) + rng.normal(0, 1.5)
            rows.append({"country": iso, "country_name": name, "year": year,
                         "indicator": indicator, "value": round(value, 2)})
    return pd.DataFrame(rows)
