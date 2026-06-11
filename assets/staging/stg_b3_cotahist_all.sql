/* @bruin

name: staging.stg_b3_cotahist_all
type: duckdb.sql
description: 'Answers: what is the canonical, deduplicated master record of all instruments traded on B3 across yearly and daily source files? Used to supply clean prices and asset classifications to downstream options models.'
tags:
  - staging
  - b3
  - cotahist
  - deduplication

materialization:
  type: view

depends:
  - raw.raw_b3_cotahist_yearly
  - raw.raw_b3_cotahist_daily

columns:
  - name: row_id
    description: Deterministic unique identifier for each trade date and symbol.
    checks:
      - name: unique
      - name: not_null
  - name: refdate
    description: Trading date.
    checks:
      - name: not_null

@bruin */

WITH raw_combined AS (
    SELECT *, 'yearly' as source_tier FROM raw.raw_b3_cotahist_yearly
    UNION ALL
    SELECT *, 'daily' as source_tier FROM raw.raw_b3_cotahist_daily
),

deduped AS (
    SELECT 
        * EXCLUDE(source_tier),
        ROW_NUMBER() OVER (
            PARTITION BY row_id 
            ORDER BY 
                CASE WHEN source_tier = 'daily' THEN 1 ELSE 2 END,
                ingested_at DESC
        ) as rnk
    FROM raw_combined
)

SELECT 
    * EXCLUDE(rnk),
    market_type IN ('070', '080') as is_option,
    CASE 
        WHEN market_type = '070' THEN 'CALL'
        WHEN market_type = '080' THEN 'PUT'
        ELSE NULL
    END as option_type,
    LEFT(symbol, 4) as underlying_ticker,
    -- Enhanced classification check
    CASE 
        WHEN market_type = '070' AND SUBSTR(symbol, 5, 1) BETWEEN 'A' AND 'L' THEN true
        WHEN market_type = '080' AND SUBSTR(symbol, 5, 1) BETWEEN 'M' AND 'X' THEN true
        ELSE false
    END as is_standard_option
FROM deduped
WHERE rnk = 1
