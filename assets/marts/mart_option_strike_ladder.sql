/* @bruin

name: marts.mart_option_strike_ladder
type: duckdb.sql
description: 'Answers: how is volume distributed across different strike prices for a given underlying and expiration? Used to identify directional positioning and hedging clusters.'
tags:
  - options
  - strike
  - positioning
  - b3

materialization:
  type: table
  strategy: create+replace

depends:
  - staging.stg_b3_options

columns:
  - name: trade_date
    type: date
    description: Trading date.
    checks:
      - name: not_null
  - name: underlying_ticker
    type: varchar
    description: Underlying asset ticker.
    checks:
      - name: not_null
  - name: expiration_date
    type: date
    description: Option expiration date.
    checks:
      - name: not_null
  - name: strike_price
    type: double
    description: Strike price of the option (R$).
  - name: financial_volume
    type: double
    description: Aggregated financial volume (R$) for this strike across all option types. High concentration indicates market focus on this price level.
  - name: trade_count
    type: integer
    description: Total trade count for this strike.
  - name: total_expiry_volume
    type: double
    description: Total financial volume (R$) for the entire expiration date. Used as denominator for share.
  - name: strike_volume_share
    type: double
    description: Percentage of expiration volume concentrated at this strike. Identifies the dominant strikes.

@bruin */

SELECT 
    refdate as trade_date,
    underlying_ticker,
    maturity_date as expiration_date,
    strike_price,
    SUM(financial_volume) as financial_volume,
    SUM(trade_count) as trade_count,
    SUM(SUM(financial_volume)) OVER (PARTITION BY refdate, underlying_ticker, maturity_date) as total_expiry_volume,
    ROUND(SUM(financial_volume) / NULLIF(SUM(SUM(financial_volume)) OVER (PARTITION BY refdate, underlying_ticker, maturity_date), 0), 4) as strike_volume_share
FROM staging.stg_b3_options
GROUP BY 1, 2, 3, 4
ORDER BY trade_date DESC, underlying_ticker ASC, expiration_date ASC, strike_price ASC
