/* @bruin

name: staging.stg_b3_options
type: duckdb.sql
description: 'Answers: what is the canonical, deduplicated, and enriched set of standard option contracts? Used as the clean foundational dataset for all downstream option marts.'
tags:
  - staging
  - options
  - b3
  - classification
connection: duckdb-default

materialization:
  type: view

depends:
  - staging.stg_b3_cotahist_all

secrets:
  - key: duckdb-default
    inject_as: duckdb-default

columns:
  - name: refdate
    type: date
    description: Trading date.
    checks:
      - name: not_null
  - name: symbol
    type: varchar
    description: Exact B3 option ticker symbol.
    checks:
      - name: not_null
  - name: underlying_ticker
    type: varchar
    description: Derived underlying stock or asset prefix (e.g., PETR4).
    checks:
      - name: not_null
  - name: option_type
    type: varchar
    description: 'Option right type: CALL or PUT.'
    checks:
      - name: not_null
      - name: accepted_values
        value:
          - CALL
          - PUT
  - name: corp_name
    type: varchar
    description: Company name from source.
  - name: isin
    type: varchar
    description: ISIN code.

@bruin */

SELECT
    refdate,
    symbol,
    underlying_ticker,
    option_type,
    is_standard_option,
    corp_name,
    isin,
    bdi_code,
    market_type,
    close_price,
    open_price,
    high_price,
    low_price,
    avg_price,
    best_bid,
    best_ask,
    trade_count,
    traded_quantity,
    financial_volume,
    strike_price,
    maturity_date,
    datediff('day', refdate, maturity_date) as days_to_expiration,
    source_file,
    ingested_at
FROM staging.stg_b3_cotahist_all
WHERE is_option = true
  AND is_standard_option = true -- Filter out noise/non-standard if any
