"""@bruin

name: marts.mart_option_greeks_iv
description: |
  Computes Black-Scholes Greeks (delta, gamma, theta, vega, rho) and implied
  volatility for every liquid option contract in the top-50 underlyings by 30-day
  volume, plus forward volatility between adjacent expiries via variance-swap
  decomposition. Reads from mart_option_daily, spot from raw B3 COTAHIST,
  and risk-free rate from raw.raw_bacen_selic. Produces two tables:
  marts.mart_option_greeks and marts.mart_option_forward_vol.
tags:
  - options
  - greeks
  - implied-volatility
  - black-scholes
  - b3
connection: duckdb-default

depends:
  - marts.mart_option_daily
  - raw.raw_b3_cotahist_daily
  - raw.raw_bacen_selic
image: python:3.11

secrets:
  - key: duckdb-default
    inject_as: duckdb-default

columns:
  - name: trade_date
    type: date
    checks:
      - name: not_null
  - name: underlying_ticker
    type: varchar
    checks:
      - name: not_null
  - name: option_symbol
    type: varchar
    checks:
      - name: not_null
  - name: implied_vol
    type: double
  - name: delta
    type: double
  - name: gamma
    type: double
  - name: theta
    type: double
  - name: vega
    type: double
  - name: rho
    type: double

@bruin"""

Black-Scholes Greeks + implied volatility + forward volatility surface.

from __future__ import annotations

import logging
import math
import sys
from pathlib import Path

import duckdb
import pandas as pd
import requests
from scipy.stats import norm

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent.parent / "data" / "local.duckdb"
SELIC_FETCH_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados"

SELIC_CODES = [2074, 4320, 12]


def get_selic_daily(conn) -> float:
    for code in [12, 2074, 4320]:
        try:
            params = "formato=json"
            if code in (12, 2074):
                params += "&dataInicial=01/01/2025&dataFinal=09/05/2026"
            resp = requests.get(
                f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados?{params}",
                timeout=15,
            )
            data = resp.json()
            if data and len(data) > 0:
                raw_val = float(data[-1]["valor"])
                if code == 12:
                    daily = raw_val
                    annual = raw_val * 100
                else:
                    annual = raw_val / 100_000
                    daily = annual / 252
                log.info(
                    "BCB series %d raw=%s annual=%.4f%% daily=%.6f",
                    code, raw_val, annual if code != 12 else daily * 100, daily,
                )
                try:
                    con2 = duckdb.connect(str(DB_PATH))
                    con2.execute("""
                        INSERT OR REPLACE INTO raw.raw_bacen_selic
                        (rate_date, selic_annual_pct, selic_daily, source)
                        VALUES (CURRENT_DATE, ?, ?, ?)
                    """, [annual, daily, f"bcb_{code}"])
                    con2.close()
                except Exception:
                    pass
                return daily
        except Exception as e:
            log.warning("BCB series %d failed: %s", code, e)

    fallback = 14.25 / 252
    log.info("Using fallback rate: %.6f", fallback)
    return fallback


def _d1_d2(S, K, T, r, sigma):
    if T <= 0 or sigma <= 0:
        return None, None
    sqrtT = math.sqrt(T)
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * sqrtT)
    d2 = d1 - sigma * sqrtT
    return d1, d2


def bs_price(S, K, T, r, sigma, opt):
    d1, d2 = _d1_d2(S, K, T, r, sigma)
    if d1 is None:
        return None
    exp_rT = math.exp(-r * T)
    if opt.upper() == "CALL":
        return S * norm.cdf(d1) - K * exp_rT * norm.cdf(d2)
    return K * exp_rT * norm.cdf(-d2) - S * norm.cdf(-d1)


def bs_greeks(S, K, T, r, sigma, opt):
    d1, d2 = _d1_d2(S, K, T, r, sigma)
    if d1 is None:
        return None, None, None, None, None
    sqrtT = math.sqrt(T)
    nd1 = norm.pdf(d1)
    cdf_d1 = norm.cdf(d1)
    exp_rT = math.exp(-r * T)
    opt_upper = opt.upper()

    delta = cdf_d1 if opt_upper == "CALL" else cdf_d1 - 1
    gamma = nd1 / (S * sigma * sqrtT)
    cdf_d2 = norm.cdf(d2)
    neg_cdf_d2 = norm.cdf(-d2)
    theta = (
        (-S * nd1 * sigma / (2 * sqrtT) - r * K * exp_rT * cdf_d2) / 365
        if opt_upper == "CALL"
        else (-S * nd1 * sigma / (2 * sqrtT) + r * K * exp_rT * neg_cdf_d2) / 365
    )
    vega = S * sqrtT * nd1 / 100
    rho = (K * T * exp_rT * (cdf_d2 if opt_upper == "CALL" else -neg_cdf_d2)) / 100

    return delta, gamma, theta, vega, rho


def implied_vol(market_price, S, K, T, r, opt):
    if T <= 0 or market_price <= 0:
        return None
    intrinsic = max(S - K, 0) if opt.upper() == "CALL" else max(K - S, 0)
    if market_price < intrinsic * 0.99:
        return None
    import scipy.optimize as sopt

    def obj(sigma):
        if sigma <= 1e-6 or sigma > 5:
            return float("inf")
        p = bs_price(S, K, T, r, sigma, opt)
        return (p - market_price) ** 2 if p is not None else float("inf")

    try:
        res = sopt.minimize_scalar(obj, bounds=(0.01, 3.0), method="bounded")
        if res.fun < 1e-4:
            return res.x
        return None
    except Exception:
        return None


def forward_vol_from_row(iv_near, T_near, iv_far, T_far):
    if None in (iv_near, iv_far) or T_near <= 0 or T_far <= T_near:
        return None
    var_near = iv_near**2 / 252 * T_near
    var_far = iv_far**2 / 252 * T_far
    fwd_var = (var_far - var_near) / (T_far - T_near) * 252
    if fwd_var < 0:
        return None
    return math.sqrt(fwd_var)


def compute_greeks(df_opts, spots, r):
    rows = []
    for _, opt in df_opts.iterrows():
        S = spots.get(opt.underlying_ticker)
        if not S or S <= 0:
            continue
        T = opt.days_to_expiration / 252
        if T <= 0:
            continue
        mid = opt.mid_price
        if mid is None or mid <= 0:
            continue
        opt_type = opt.option_type
        K = opt.strike_price
        iv = implied_vol(mid, S, K, T, r, opt_type)
        if iv is None:
            continue
        greeks = bs_greeks(S, K, T, r, iv, opt_type)
        if greeks[0] is None:
            continue
        delta, gamma, theta, vega, rho = greeks
        moneyness = math.log(S / K) / math.sqrt(T) if T > 0 else 0
        rows.append(
            {
                "trade_date": opt.trade_date,
                "underlying_ticker": opt.underlying_ticker,
                "option_symbol": opt.option_symbol,
                "option_type": opt_type,
                "strike_price": K,
                "expiration_date": opt.expiration_date,
                "days_to_expiration": opt.days_to_expiration,
                "spot_price": S,
                "mid_price": mid,
                "implied_vol": iv,
                "iv_pct": iv * 100,
                "moneyness": moneyness,
                "delta": delta,
                "gamma": gamma,
                "theta": theta,
                "vega": vega,
                "rho": rho,
                "risk_free_rate": r,
            }
        )
    return pd.DataFrame(rows)


def compute_forward_vol_surface(df_greeks, T_min=14, T_max=365):
    df = df_greeks[
        (df_greeks.iv_pct.notna())
        & (df_greeks.days_to_expiration >= T_min)
        & (df_greeks.days_to_expiration <= T_max)
        & (df_greeks.moneyness.between(-0.05, 0.05))
    ].copy()
    rows = []
    for (ut, td), grp in df.groupby(["underlying_ticker", "trade_date"]):
        grp = grp.sort_values("days_to_expiration").reset_index(drop=True)
        for i in range(len(grp) - 1):
            near = grp.iloc[i]
            far = grp.iloc[i + 1]
            fwd = forward_vol_from_row(
                near.implied_vol, near.days_to_expiration,
                far.implied_vol, far.days_to_expiration,
            )
            if fwd is None:
                continue
            rows.append(
                {
                    "trade_date": td,
                    "underlying_ticker": ut,
                    "expiry_near": near.expiration_date,
                    "expiry_far": far.expiration_date,
                    "T_near": near.days_to_expiration,
                    "T_far": far.days_to_expiration,
                    "iv_near": near.implied_vol,
                    "iv_far": far.implied_vol,
                    "forward_vol": fwd,
                    "forward_vol_pct": fwd * 100,
                    "spot_at_near": near.spot_price,
                    "spot_at_far": far.spot_price,
                    "iv_term_structure": "contango" if fwd > near.implied_vol else "backwardation",
                }
            )
    return pd.DataFrame(rows)


def top50_by_vol(conn):
    rows = conn.execute("""
        SELECT underlying_ticker, SUM(financial_volume) AS total_vol
        FROM marts.mart_option_daily
        WHERE trade_date >= CURRENT_DATE - INTERVAL '30 days'
        GROUP BY underlying_ticker
        ORDER BY total_vol DESC
        LIMIT 50
    """).fetchall()
    return [r[0] for r in rows]


def load_options(conn, tickers, dte_min=3, dte_max=90):
    placeholders = ",".join([f"'{t}'" for t in tickers])
    df = conn.execute(f"""
        WITH latest_date AS (
            SELECT underlying_ticker, MAX(trade_date) AS max_date
            FROM marts.mart_option_daily
            WHERE underlying_ticker IN ({placeholders})
            GROUP BY underlying_ticker
        )
        SELECT o.*
        FROM marts.mart_option_daily o
        JOIN latest_date ld
          ON o.underlying_ticker = ld.underlying_ticker
         AND o.trade_date = ld.max_date
        WHERE o.days_to_expiration BETWEEN {dte_min} AND {dte_max}
          AND o.best_bid > 0 AND o.best_ask > 0
        ORDER BY o.underlying_ticker, o.expiration_date, o.strike_price
    """).df()
    if df.empty:
        return df
    df["mid_price"] = (df["best_bid"] + df["best_ask"]) / 2
    return df


def main():
    conn = duckdb.connect(str(DB_PATH), read_only=False)
    r = get_selic_daily(conn)
    log.info("Risk-free rate daily=%.7f annual=%.4f%%", r, r * 252 * 100)

    tickers = top50_by_vol(conn)
    log.info("Top 50 by volume: %s", tickers[:5])

    spots = {}
    for t in tickers:
        row = conn.execute(f"""
            WITH latest AS (
                SELECT refdate, symbol, close_price,
                       ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY refdate DESC) AS rn
                FROM raw.raw_b3_cotahist_daily
                WHERE LEFT(symbol, 4) = '{t}'
                  AND market_type NOT IN ('070', '080')
                  AND close_price > 0
                UNION ALL
                SELECT refdate, symbol, close_price,
                       ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY refdate DESC) AS rn
                FROM raw.raw_b3_cotahist_yearly
                WHERE LEFT(symbol, 4) = '{t}'
                  AND market_type NOT IN ('070', '080')
                  AND close_price > 0
            )
            SELECT close_price FROM latest WHERE rn = 1 LIMIT 1
        """).fetchone()
        if row and row[0]:
            spots[t] = float(row[0])

    if not spots:
        log.error("No spot prices found in raw_b3_cotahist. Check staging.")
        conn.close()
        return

    log.info("Spot prices for %d underlyings", len(spots))

    df_opts = load_options(conn, tickers)
    log.info("Loaded %d option records for Greeks computation", len(df_opts))

    if df_opts.empty:
        log.warning("No options found. Check mart_option_daily.")
        conn.close()
        return

    df_greeks = compute_greeks(df_opts, spots, r)
    log.info("Greeks computed: %d rows", len(df_greeks))

    if not df_greeks.empty:
        conn.execute("CREATE SCHEMA IF NOT EXISTS marts")
        conn.execute("DROP TABLE IF EXISTS marts.mart_option_greeks")
        conn.execute("CREATE TABLE marts.mart_option_greeks AS SELECT * FROM df_greeks")
        log.info("Wrote %d rows to marts.mart_option_greeks", len(df_greeks))

        df_fwd = compute_forward_vol_surface(df_greeks)
        if not df_fwd.empty:
            conn.execute("DROP TABLE IF EXISTS marts.mart_option_forward_vol")
            conn.execute("CREATE TABLE marts.mart_option_forward_vol AS SELECT * FROM df_fwd")
            log.info("Wrote %d forward-vol rows", len(df_fwd))

    conn.close()
    log.info("Done")


if __name__ == "__main__":
    main()
