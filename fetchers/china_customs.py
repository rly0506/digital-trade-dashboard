"""China customs / NBS data via akshare. Returns (DataFrame, meta)."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import pandas as pd

from config import CACHE_DIR, SEED_DIR

log = logging.getLogger(__name__)

SOURCE = {
    "name": "China Customs / NBS (via akshare)",
    "url": "http://www.customs.gov.cn/",
    "label": "中国海关总署",
}


def fetch_china_trade_monthly() -> tuple[pd.DataFrame, dict]:
    cache = CACHE_DIR / "china_trade_monthly.parquet"
    if cache.exists():
        try:
            df = pd.read_parquet(cache)
            if not df.empty:
                return df, _meta(df, cache, status="cache")
        except Exception:
            cache.unlink(missing_ok=True)

    error_reason: str | None = None
    try:
        import akshare as ak
        raw = ak.macro_china_hgjck()
        df = _normalize_hgjck(raw)
        if not df.empty:
            df.to_parquet(cache, index=False)
            return df, _meta(df, cache, status="live")
        error_reason = "akshare returned empty data"
    except Exception as exc:
        log.warning("akshare hgjck failed: %s — trying seed fallback.", exc)
        error_reason = f"{type(exc).__name__}: {exc}"[:200]

    # Prefer the bundled seed parquet (real historical data) over random sample.
    seed = SEED_DIR / "china_trade_monthly.parquet"
    if seed.exists():
        try:
            df = pd.read_parquet(seed)
            return df, _meta(df, seed, status="seed",
                             error_reason=error_reason)
        except Exception as exc:
            log.warning("seed parquet read failed: %s", exc)

    df = _sample()
    return df, _meta(df, None, status="sample", error_reason=error_reason)


def _meta(df: pd.DataFrame, cache_path, *, status: str,
          error_reason: str | None = None) -> dict:
    fetched_at = (datetime.fromtimestamp(cache_path.stat().st_mtime, tz=timezone.utc)
                  if cache_path and cache_path.exists() else datetime.now(tz=timezone.utc))
    return {
        "source": SOURCE,
        "status": status,
        "is_sample": status == "sample",
        "error_reason": error_reason,
        "cache_path": str(cache_path) if cache_path else None,
        "fetched_at": fetched_at,
        "rows": len(df),
        "date_min": df["date"].min() if not df.empty else None,
        "date_max": df["date"].max() if not df.empty else None,
    }


def _normalize_hgjck(raw: pd.DataFrame) -> pd.DataFrame:
    if raw is None or raw.empty:
        return pd.DataFrame()
    df = raw.copy()
    df.columns = [str(c).strip() for c in df.columns]
    date_col = next((c for c in df.columns if any(k in c for k in ("月份", "日期", "date"))), df.columns[0])
    exp_col = next((c for c in df.columns if "出口" in c and "金额" in c), None)
    imp_col = next((c for c in df.columns if "进口" in c and "金额" in c), None)
    if exp_col is None or imp_col is None:
        exp_col = exp_col or next((c for c in df.columns if "出口" in c), None)
        imp_col = imp_col or next((c for c in df.columns if "进口" in c), None)
    if exp_col is None or imp_col is None:
        return pd.DataFrame()
    # akshare returns dates like "2026年05月份" — normalize before parsing.
    normalized = (df[date_col].astype(str)
                              .str.replace("年", "-", regex=False)
                              .str.replace("月份", "", regex=False)
                              .str.replace("月", "", regex=False))
    # akshare's hgjck endpoint historically returned 亿美元 but as of 2024 it
    # publishes 千美元 (USD thousands). Detect by magnitude and rescale to 亿美元.
    raw_exp = pd.to_numeric(df[exp_col], errors="coerce")
    raw_imp = pd.to_numeric(df[imp_col], errors="coerce")
    # If the typical monthly figure is > 1e6, the unit must be thousands of USD,
    # not 亿美元 (which would otherwise mean monthly trade > 1e6 亿美元 = 100 万亿
    # USD, impossible). Divide by 1e5 to convert 千美元 → 亿美元.
    median_exp = raw_exp.dropna().abs().median()
    if pd.notna(median_exp) and median_exp > 1e6:
        raw_exp = raw_exp / 1e5
        raw_imp = raw_imp / 1e5
    out = pd.DataFrame({
        "date": pd.to_datetime(normalized, format="%Y-%m", errors="coerce"),
        "exports_usd_100mn": raw_exp,
        "imports_usd_100mn": raw_imp,
    }).dropna(subset=["date"]).sort_values("date").reset_index(drop=True)
    out["balance_usd_100mn"] = out["exports_usd_100mn"] - out["imports_usd_100mn"]
    return out


def _sample() -> pd.DataFrame:
    import numpy as np
    rng = np.random.default_rng(42)
    dates = pd.date_range("2019-01-01", periods=72, freq="MS")
    exports = 2000 + np.arange(len(dates)) * 8 + rng.normal(0, 80, len(dates))
    imports = 1600 + np.arange(len(dates)) * 6 + rng.normal(0, 70, len(dates))
    return pd.DataFrame({
        "date": dates,
        "exports_usd_100mn": exports.round(1),
        "imports_usd_100mn": imports.round(1),
        "balance_usd_100mn": (exports - imports).round(1),
    })
