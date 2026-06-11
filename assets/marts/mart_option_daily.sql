/* @bruin

name: marts.mart_option_daily
type: duckdb.sql
description: 'Answers: what are the specific prices, volumes, and bid/ask quotes for every listed option contract that traded today? Used as the base granular contract table.'
tags:
  - options
  - daily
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
    description: Trading date of the option contract.
    checks:
      - name: not_null
  - name: underlying_ticker
    type: varchar
    description: Underlying stock or asset prefix (e.g., PETR4, VALE3) for the option.
  - name: option_symbol
    type: varchar
    description: Exact B3 option ticker symbol (e.g., PETRA315).
    checks:
      - name: not_null
  - name: option_type
    type: varchar
    description: 'Option right type: CALL or PUT.'
    checks:
      - name: not_null

@bruin */

SELECT
    refdate as trade_date,
    underlying_ticker,
    symbol as option_symbol,
    option_type,
    strike_price,
    maturity_date as expiration_date,
    days_to_expiration,
    open_price,
    high_price,
    low_price,
    close_price,
    avg_price,
    best_bid,
    best_ask,
    ROUND(best_ask - best_bid, 4) as spread_value,
    trade_count,
    traded_quantity,
    financial_volume,
    source_file,
    ingested_at
FROM staging.stg_b3_options
