"""@bruin

name: raw.raw_bacen_selic_py
description: |
  Fetches the SELIC rate from the Banco Central do Brasil SGS API (series 4320, 2074, 12).
  Falls back to a hardcoded rate if all API calls fail. Writes result to the
  raw.raw_bacen_selic table used by mart_option_greeks_iv for risk-free rate.
tags:
  - raw
  - bacen
  - selic
  - risk-free-rate
connection: duckdb-default
image: python:3.11

depends:
  - raw.raw_b3_cotahist_daily

secrets:
  - key: duckdb-default
    inject_as: duckdb-default

@bruin"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from datetime import date, datetime

import requests
import duckdb

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)


# ── BCB SGS API ────────────────────────────────────────────────────────────────

BCB_BASE = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados"
SERIES_CODES = [4320, 2074, 12]   # SELIC-over, likely CDI/SELIC target, CDI

FETCH_TIMEOUT_SEC = 30
MAX_RETRIES = 2
RETRY_DELAY_SEC = 3


def _fetch_bcb_series(code: int, start: str, end: str) -> list[dict]:
    url = BCB_BASE.format(code=code)
    params = {"formato": "json", "dataInicial": start, "dataFinal": end}
    resp = requests.get(url, params=params, timeout=FETCH_TIMEOUT_SEC)
    resp.raise_for_status()
    return resp.json()


def fetch_selic(start: str = "01/01/2024", end: str = "09/05/2026") -> tuple[float, date, str]:
    """
    Attempt to fetch SELIC from BCB SGS API (series 4320, then 2074, then 12).

    Returns
    -------
    (annual_rate_pct, rate_date, source)
        annual_rate_pct : e.g. 14.25
        rate_date       : date of the rate
        source          : 'bcb_4320' | 'bcb_2074' | 'bcb_12' | 'fallback'

    Falls back to hardcoded 14.25% if all API calls fail.
    """
    for code, label in [(4320, "bcb_4320"), (2074, "bcb_2074"), (12, "bcb_12")]:
        for attempt in range(MAX_RETRIES):
            try:
                data = _fetch_bcb_series(code, start, end)
                if data:
                    record = data[-1]
                    raw_val = float(record["valor"])
                    rate_date = datetime.strptime(record["data"], "%d/%m/%Y").date()
                    annual_pct = raw_val / 100_000
                    if 1.0 <= annual_pct <= 30.0:
                        log.info("Fetched SELIC from BCB series %d: %s = %.4f%%",
                                 code, rate_date, annual_pct)
                        return annual_pct, rate_date, label
                    elif code == 12 and 0.01 <= raw_val <= 0.2:
                        daily_pct = raw_val
                        annual_pct2 = raw_val * 100
                        log.info("Fetched CDI from BCB series %d: %s = %.4f%% daily=%.6f",
                                 code, rate_date, annual_pct2, daily_pct)
                        return annual_pct2, rate_date, label
                    else:
                        log.warning("BCB series %d returned out-of-range value: %s (%.4f%%) — trying next",
                                    code, rate_date, annual_pct)
            except Exception as exc:
                log.warning("BCB series %d attempt %d failed: %s", code, attempt + 1, exc)
                time.sleep(RETRY_DELAY_SEC)

    log.warning("All BCB sources failed — using fallback rate 14.25%%")
    return 14.25, date.today(), "fallback"


# ── DuckDB write ───────────────────────────────────────────────────────────────

DB_PATH = Path(__file__).parent.parent.parent / "data" / "local.duckdb"


def upsert_selic(rate_pct: float, rate_date: date, source: str) -> None:
    con = duckdb.connect(str(DB_PATH))
    con.execute("""
        CREATE SCHEMA IF NOT EXISTS raw
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS raw.raw_bacen_selic (
            rate_date   DATE PRIMARY KEY,
            selic_annual_pct  DOUBLE,
            selic_daily       DOUBLE,
            source            VARCHAR
        )
    """)
    daily = rate_pct / 252
    con.execute("""
        INSERT OR REPLACE INTO raw.raw_bacen_selic (rate_date, selic_annual_pct, selic_daily, source)
        VALUES (?, ?, ?, ?)
    """, [rate_date, rate_pct, daily, source])
    log.info("Wrote SELIC to DuckDB: %s = %.4f%% (%s)", rate_date, rate_pct, source)
    con.close()


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    rate_pct, rate_date, source = fetch_selic()
    upsert_selic(rate_pct, rate_date, source)
    print(f"SELIC rate: {rate_date} = {rate_pct:.4f}% ({source})")


if __name__ == "__main__":
    main()