/* @bruin

name: marts.mart_expiry_daily
type: duckdb.sql
description: 'Answers: where is the options volume concentrated across different expiration dates for each underlying? Used to identify rollover pressure and front-month crowding.'
tags:
  - options
  - expiry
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
    description: Option expiration date (maturity_date). Used to bucket activity by maturity.
    checks:
      - name: not_null
  - name: days_to_expiration
    type: integer
    description: Calendar days remaining until expiration. Values below 10 typically indicate front-month rollover.
  - name: option_series_count
    type: integer
    description: Number of active option series for this expiration. Indicates breadth of trading.
  - name: call_series_count
    type: integer
    description: Number of active CALL series for this expiration.
  - name: put_series_count
    type: integer
    description: Number of active PUT series for this expiration.
  - name: total_trade_count
    type: integer
    description: Total number of trades across all series for this expiration.
  - name: total_traded_quantity
    type: integer
    description: Total contracts traded for this expiration.
  - name: total_financial_volume
    type: double
    description: Total financial volume (R$) across all series for this expiration. High volume indicates focus on this maturity.
  - name: max_contract_volume
    type: double
    description: Highest single-contract volume for this expiration. High ratio of max to total indicates single-contract crowding.

@bruin */

SELECT
    refdate as trade_date,
    underlying_ticker,
    maturity_date as expiration_date,
    MIN(days_to_expiration) as days_to_expiration,
    COUNT(DISTINCT symbol) as option_series_count,
    COUNT(DISTINCT CASE WHEN option_type = 'CALL' THEN symbol END) as call_series_count,
    COUNT(DISTINCT CASE WHEN option_type = 'PUT' THEN symbol END) as put_series_count,
    SUM(trade_count) as total_trade_count,
    SUM(traded_quantity) as total_traded_quantity,
    SUM(financial_volume) as total_financial_volume,
    MAX(financial_volume) as max_contract_volume
FROM staging.stg_b3_options
GROUP BY trade_date, underlying_ticker, expiration_date
