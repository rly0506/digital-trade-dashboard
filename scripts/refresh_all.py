"""Manually refresh all data caches. Useful before a demo."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import CACHE_DIR, HS_CODES, WB_INDICATORS
from fetchers import china_customs, comtrade, oecd, worldbank


def main() -> None:
    for f in CACHE_DIR.glob("*.parquet"):
        f.unlink()
        print(f"removed {f.name}")

    print("→ World Bank")
    for code in WB_INDICATORS:
        df, meta = worldbank.fetch_indicator(code)
        tag = meta.get("status", "unknown").upper()
        print(f"  [{tag}] {code}: {len(df)} rows ({meta.get('year_max')})")

    print("→ OECD Digital Trade")
    df, meta = oecd.fetch_digital_trade()
    tag = meta.get("status", "unknown").upper()
    print(f"  [{tag}] rows: {len(df)} (up to {meta.get('year_max')})")

    print("→ OECD BATIS")
    df, meta = oecd.fetch_services_bilateral()
    tag = meta.get("status", "unknown").upper()
    print(f"  [{tag}] rows: {len(df)} (up to {meta.get('year_max')})")

    print("→ UN Comtrade")
    df, meta = comtrade.fetch_china_exports(list(HS_CODES.keys()))
    tag = meta.get("status", "unknown").upper()
    print(f"  [{tag}] rows: {len(df)} (up to {meta.get('year_max')})")

    print("→ China customs (akshare)")
    df, meta = china_customs.fetch_china_trade_monthly()
    tag = meta.get("status", "unknown").upper()
    last = meta.get('date_max')
    print(f"  [{tag}] rows: {len(df)} (up to {last.strftime('%Y-%m') if last is not None else '?'})")

    print("done.")


if __name__ == "__main__":
    main()
