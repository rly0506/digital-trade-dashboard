"""UN Comtrade fetcher (free public endpoint). Returns (DataFrame, meta)."""
from __future__ import annotations

import hashlib
import logging
import time
from datetime import datetime, timezone
from typing import Iterable

import pandas as pd
import requests

from config import CACHE_DIR, COMTRADE_PARTNERS, DEFAULT_COMTRADE_PARTNERS, HS_CODES, SEED_DIR

log = logging.getLogger(__name__)

PUBLIC_URL = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"

SOURCE = {
    "name": "UN Comtrade (Public)",
    "url": "https://comtradeplus.un.org/",
    "label": "联合国贸易数据库",
}


def fetch_china_exports(hs_codes: Iterable[str] | None = None,
                        years: Iterable[int] | None = None,
                        partner_codes: Iterable[str] | None = None
                        ) -> tuple[pd.DataFrame, dict]:
    """China exports by HS heading. If years is None, fetches the last 5 calendar years
    up to the current year (Comtrade only has full data ~1-2 years lagging)."""
    hs_codes = list(hs_codes or HS_CODES.keys())
    partner_codes = list(partner_codes or DEFAULT_COMTRADE_PARTNERS)
    if years is None:
        import datetime
        current = datetime.date.today().year
        years = list(range(current - 5, current + 1))
    else:
        years = list(years)
    key = _cache_key(hs_codes, partner_codes)
    cache = CACHE_DIR / f"comtrade_cn_exp_{min(years)}_{max(years)}_{key}.parquet"

    if cache.exists():
        try:
            df = pd.read_parquet(cache)
            return df, _meta(df, cache, status="cache")
        except Exception:
            cache.unlink(missing_ok=True)

    rows: list[dict] = []
    errors: list[str] = []
    for year in years:
        params = {
            "reporterCode": "156", "partnerCode": ",".join(partner_codes),
            "period": str(year), "cmdCode": ",".join(hs_codes),
            "flowCode": "X", "maxRecords": "500",
        }
        try:
            resp = requests.get(PUBLIC_URL, params=params, timeout=15)
            resp.raise_for_status()
            data = resp.json().get("data", []) or []
            for r in data:
                rows.append({
                    "year": year,
                    "hs_code": str(r.get("cmdCode", "")),
                    "hs_label": HS_CODES.get(str(r.get("cmdCode", "")), str(r.get("cmdCode", ""))),
                    "partner_code": str(r.get("partnerCode", "")),
                    "partner_name": _partner_name(str(r.get("partnerCode", "")), r.get("partnerDesc")),
                    "partner_group": _partner_group(str(r.get("partnerCode", "")), r.get("partnerDesc")),
                    "value_usd": float(r.get("primaryValue", 0) or 0),
                })
            time.sleep(1.0)
        except Exception as exc:
            errors.append(f"{year}: {exc}")
            log.warning("Comtrade fetch failed for %s: %s", year, exc)
            if not rows:
                break

    if not rows:
        if errors:
            reason = "; ".join(errors[:3])
            log.warning("Comtrade empty after API errors — trying seed fallback.")
            seed = SEED_DIR / "comtrade_cn_exp.parquet"
            if seed.exists():
                try:
                    df = pd.read_parquet(seed)
                    return df, _meta(df, seed, status="seed", error_reason=reason)
                except Exception as e2:
                    log.warning("Comtrade seed read failed: %s", e2)
            df = _sample(hs_codes, years, partner_codes)
            return df, _meta(df, None, status="sample", error_reason=reason)
        log.warning("Comtrade returned no rows.")
        return pd.DataFrame(), _meta(pd.DataFrame(), None, status="no_data")

    df = pd.DataFrame(rows)
    df.to_parquet(cache, index=False)
    status = "partial" if errors else "live"
    reason = "; ".join(errors[:3]) if errors else None
    return df, _meta(df, cache, status=status, error_reason=reason)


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
        "year_min": int(df["year"].min()) if not df.empty else None,
        "year_max": int(df["year"].max()) if not df.empty else None,
    }


def _cache_key(hs_codes: list[str], partner_codes: list[str]) -> str:
    raw = "|".join(sorted(hs_codes)) + "::" + "|".join(sorted(partner_codes))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]


def _partner_name(code: str, fallback: object = None) -> str:
    conf = COMTRADE_PARTNERS.get(code)
    if conf:
        return conf["label"]
    if fallback:
        return str(fallback)
    return code


def _partner_group(code: str, fallback: object = None) -> str:
    conf = COMTRADE_PARTNERS.get(code)
    if conf:
        return conf["group"]
    if fallback:
        return str(fallback)
    return code


def _sample(hs_codes: list[str], years: list[int], partner_codes: list[str]) -> pd.DataFrame:
    import numpy as np
    rng = np.random.default_rng(20260610)
    rows = []
    group_weights = {
        "世界合计": 1.0,
        "美国": 0.24,
        "日韩港": 0.18,
        "欧洲主要市场": 0.22,
        "东盟主要市场": 0.26,
    }
    for hs in hs_codes:
        base = rng.uniform(5e9, 1.2e11)
        growth = rng.uniform(0.02, 0.15)
        for code in partner_codes:
            group = _partner_group(code)
            if group == "世界合计":
                partner_weight = 1.0
            else:
                siblings = [c for c in partner_codes if _partner_group(c) == group]
                partner_weight = group_weights.get(group, 0.08) / max(len(siblings), 1)
                partner_weight *= rng.uniform(0.75, 1.25)
            for i, year in enumerate(sorted(years)):
                value = base * partner_weight * (1 + growth) ** i * rng.uniform(0.9, 1.1)
                rows.append({
                    "year": year,
                    "hs_code": hs,
                    "hs_label": HS_CODES.get(hs, hs),
                    "partner_code": code,
                    "partner_name": _partner_name(code),
                    "partner_group": group,
                    "value_usd": round(value, 2),
                })
    return pd.DataFrame(rows)
