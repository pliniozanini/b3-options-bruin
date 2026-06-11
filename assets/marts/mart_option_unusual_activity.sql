/* @bruin

name: marts.mart_option_unusual_activity
type: duckdb.sql
description: 'Answers: which specific option contracts traded with significantly higher volume or trade count than their normal baseline? Used to screen for potential unusual flow.'
tags:
  - options
  - unusual-activity
  - monitoring
  - b3
connection: duckdb-default

materialization:
  type: table
  strategy: create+replace

depends:
  - staging.stg_b3_options

secrets:
  - key: duckdb-default
    inject_as: duckdb-default

columns:
  - name: trade_date
    type: DATE
    description: Trading date.
    checks:
      - name: not_null
  - name: option_symbol
    type: VARCHAR
    description: Exact B3 option ticker symbol.
    checks:
      - name: not_null
  - name: volume_spike_factor
    type: DOUBLE
    description: 'Ratio of current volume to trailing 10-day average. Values >3 are flagged as unusual. Note: this is a heuristic based on volume concentration, not a predictive model.'
  - name: expiration_date
    type: DATE
    description: Option expiration date.
  - name: strike_price
    type: FLOAT
    description: Strike price of the option contract (R$).
  - name: underlying_ticker
    type: VARCHAR
    description: Underlying asset ticker.
  - name: option_type
    type: VARCHAR
    description: CALL or PUT.
  - name: financial_volume
    type: FLOAT
    description: Total financial volume (R$) for the contract on this date.
  - name: trade_count
    type: INTEGER
    description: Total number of distinct trades for the contract.
  - name: close_price
    type: FLOAT
    description: Closing price of the option contract (R$).
  - name: trade_spike_factor
    type: DOUBLE
    description: 'Ratio of current trade count to trailing 10-day average. Note: heuristic signal based on trailing averages.'

@bruin */

WITH daily_stats AS (
    SELECT
        refdate as trade_date,
        symbol as option_symbol,
        underlying_ticker,
        option_type,
        maturity_date as expiration_date,
        strike_price,
        financial_volume,
        trade_count,
        close_price
    FROM staging.stg_b3_options
),

trailing_stats AS (
    SELECT
        *,
        AVG(financial_volume) OVER (
            PARTITION BY option_symbol 
            ORDER BY trade_date 
            ROWS BETWEEN 11 PRECEDING AND 1 PRECEDING
        ) as avg_volume_10d,
        AVG(trade_count) OVER (
            PARTITION BY option_symbol 
            ORDER BY trade_date 
            ROWS BETWEEN 11 PRECEDING AND 1 PRECEDING
        ) as avg_trades_10d
    FROM daily_stats
)

SELECT
    * EXCLUDE(avg_volume_10d, avg_trades_10d),
    ROUND(financial_volume / NULLIF(avg_volume_10d, 0), 2) as volume_spike_factor,
    ROUND(trade_count / NULLIF(avg_trades_10d, 0), 2) as trade_spike_factor
FROM trailing_stats
WHERE financial_volume > 10000 -- Minimum liquidity filter
  AND (
      (avg_volume_10d > 0 AND financial_volume / avg_volume_10d > 3) OR 
      (avg_trades_10d > 0 AND trade_count / avg_trades_10d > 3)
  )
ORDER BY trade_date DESC, volume_spike_factor DESC
