/* @bruin

name: marts.mart_underlying_daily
type: duckdb.sql
description: 'Answers: which underlying names had the highest option activity, and did the activity spike unusually compared to their own recent history? Used to rank names for morning scans.'
tags:
  - options
  - underlying
  - monitoring
  - b3
connection: duckdb-default

materialization:
  type: view

depends:
  - staging.stg_b3_options

secrets:
  - key: duckdb-default
    inject_as: duckdb-default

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
  - name: active_series_count
    type: integer
    description: Count of distinct option contracts that traded for this underlying. High values indicate broad chain participation.
  - name: total_financial_volume
    type: double
    description: Sum of financial volume (R$) across all option contracts for this underlying on this date. Used to rank names by options market participation.
  - name: pcr_volume
    type: double
    description: Put/Call ratio based on financial volume. Values above 1 indicate more money flowing into puts than calls.
  - name: composite_volume_spike
    type: double
    description: 'Ratio of total underlying option volume vs its 10-day trailing average. Values >2 indicate unusual aggregate activity. Note: heuristic signal based on trailing averages, not an investment signal.'
  - name: pcr_volatility_divergence
    type: double
    description: 'Ratio of current PCR vs its 10-day trailing average. High values indicate a sudden bearish shift. Note: heuristic signal based on trailing averages.'

@bruin */

WITH daily_aggregates AS (
    SELECT
        refdate as trade_date,
        underlying_ticker,
        COUNT(DISTINCT symbol) as active_series_count,
        COUNT(DISTINCT CASE WHEN option_type = 'CALL' THEN symbol END) as active_call_series,
        COUNT(DISTINCT CASE WHEN option_type = 'PUT' THEN symbol END) as active_put_series,
        SUM(trade_count) as total_trades,
        SUM(traded_quantity) as total_traded_quantity,
        SUM(financial_volume) as total_financial_volume,
        SUM(CASE WHEN option_type = 'PUT' THEN financial_volume ELSE 0 END) as put_volume,
        SUM(CASE WHEN option_type = 'CALL' THEN financial_volume ELSE 0 END) as call_volume,
        SUM(CASE WHEN option_type = 'PUT' THEN trade_count ELSE 0 END) as put_trade_count,
        SUM(CASE WHEN option_type = 'CALL' THEN trade_count ELSE 0 END) as call_trade_count,
        MIN(maturity_date) as nearest_expiration_date
    FROM staging.stg_b3_options
    GROUP BY 1, 2
),

moving_averages AS (
    SELECT
        *,
        AVG(total_financial_volume) OVER (
            PARTITION BY underlying_ticker 
            ORDER BY trade_date 
            ROWS BETWEEN 10 PRECEDING AND 1 PRECEDING
        ) as avg_volume_10d,
        AVG(put_volume / NULLIF(call_volume, 0)) OVER (
            PARTITION BY underlying_ticker 
            ORDER BY trade_date 
            ROWS BETWEEN 10 PRECEDING AND 1 PRECEDING
        ) as avg_pcr_10d
    FROM daily_aggregates
)

SELECT
    trade_date,
    underlying_ticker,
    active_series_count,
    active_call_series,
    active_put_series,
    total_trades,
    total_traded_quantity,
    total_financial_volume,
    put_volume,
    call_volume,
    put_trade_count,
    call_trade_count,
    nearest_expiration_date,
    ROUND(
        put_volume / NULLIF(call_volume, 0), 
    4) as pcr_volume,
    ROUND(
        put_trade_count / NULLIF(call_trade_count, 0), 
    4) as pcr_trade_count,
    ROUND(total_financial_volume / NULLIF(avg_volume_10d, 0), 2) as composite_volume_spike,
    ROUND(
        (put_volume / NULLIF(call_volume, 0)) / NULLIF(avg_pcr_10d, 0), 
    2) as pcr_volatility_divergence
FROM moving_averages
WHERE avg_volume_10d IS NOT NULL
