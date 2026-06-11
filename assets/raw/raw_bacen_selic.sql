/* @bruin

name: raw.raw_bacen_selic
type: duckdb.sql
description: |
  Cached SELIC rate from the Banco Central do Brasil SGS API.
  Primary: BCB series 12 (CDI daily rates). Fallback: series 2074, 4320.
  Updated by raw_bacen_selic.py on each pipeline run. SELIC is the risk-free
  rate used in Black-Scholes Greeks and IV calculations.
tags:
  - raw
  - bacen
  - selic
  - risk-free-rate
  - b3
connection: duckdb-default

materialization:
  type: table
  strategy: create+replace

depends:
  - raw.raw_b3_cotahist_daily

secrets:
  - key: duckdb-default
    inject_as: duckdb-default

columns:
  - name: rate_date
    type: date
    checks:
      - name: not_null
      - name: unique
  - name: selic_annual_pct
    type: double
    checks:
      - name: not_null
  - name: selic_daily
    type: double
    checks:
      - name: not_null
  - name: source
    type: varchar

@bruin */

SELECT
    rate_date,
    selic_annual_pct,
    selic_daily,
    source
FROM raw.raw_bacen_selic
ORDER BY rate_date DESC
LIMIT 1
