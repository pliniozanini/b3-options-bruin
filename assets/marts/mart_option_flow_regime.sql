/* @bruin

name: marts.mart_option_flow_regime
type: duckdb.sql
description: 'Answers: is this underlying''s option activity elevated, declining, or stable relative to its own trailing history? Used to provide context for daily flow signals.'
tags:
  - options
  - flow-regime
  - monitoring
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
  - name: total_volume
    type: double
    description: Total financial volume (R$) across all option contracts for this underlying on this date.
  - name: total_trades
    type: integer
    description: Total number of trades across all options for this underlying.
  - name: call_volume
    type: double
    description: Total financial volume (R$) of CALL options.
  - name: put_volume
    type: double
    description: Total financial volume (R$) of PUT options.
  - name: avg_vol_20d
    type: double
    description: 20-day trailing average of total financial volume (R$). Used as the baseline for regime classification.
  - name: vol_z_score
    type: double
    description: 'Z-score of today''s volume relative to the 20-day average. Note: statistical heuristic, not an investment signal.'
  - name: regime_label
    type: varchar
    description: 'Classification of the day''s activity level (SHOCK, ACCELERATING, STABLE, FADING) based on Z-score thresholds. Note: heuristic classification model.'
  - name: pcr_financial
    type: double
    description: Put/Call ratio based on financial volume.

@bruin */

WITH daily_totals AS (
    SELECT 
        refdate as trade_date,
        underlying_ticker,
        SUM(financial_volume) as total_volume,
        SUM(trade_count) as total_trades,
        SUM(CASE WHEN option_type = 'CALL' THEN financial_volume ELSE 0 END) as call_volume,
        SUM(CASE WHEN option_type = 'PUT' THEN financial_volume ELSE 0 END) as put_volume
    FROM staging.stg_b3_options
    GROUP BY 1, 2
),

stats AS (
    SELECT 
        *,
        AVG(total_volume) OVER (PARTITION BY underlying_ticker ORDER BY trade_date ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING) as avg_vol_20d,
        STDDEV(total_volume) OVER (PARTITION BY underlying_ticker ORDER BY trade_date ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING) as std_vol_20d
    FROM daily_totals
),

z_scores AS (
    SELECT 
        *,
        (total_volume - avg_vol_20d) / NULLIF(std_vol_20d, 0) as vol_z_score
    FROM stats
)

SELECT 
    trade_date,
    underlying_ticker,
    total_volume,
    total_trades,
    call_volume,
    put_volume,
    avg_vol_20d,
    vol_z_score,
    CASE 
        WHEN vol_z_score > 3 THEN 'SHOCK'
        WHEN vol_z_score > 1.5 THEN 'ACCELERATING'
        WHEN vol_z_score < -1.5 THEN 'FADING'
        ELSE 'STABLE'
    END as regime_label,
    ROUND(put_volume / NULLIF(call_volume, 0), 2) as pcr_financial
FROM z_scores
WHERE avg_vol_20d IS NOT NULL
ORDER BY trade_date DESC, vol_z_score DESC
