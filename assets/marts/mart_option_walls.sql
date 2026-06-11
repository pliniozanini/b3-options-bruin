/* @bruin

name: marts.mart_option_walls
type: duckdb.sql
description: 'Answers: what are the dominant call and put strikes by volume, and how far are they from the current spot price? Used to highlight potential technical support or resistance levels.'
tags:
  - options
  - walls
  - technical-analysis
  - b3

materialization:
  type: table
  strategy: create+replace

depends:
  - staging.stg_b3_options
  - staging.stg_b3_cotahist_all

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
  - name: spot_price
    type: double
    description: Close price of the underlying asset (R$) on the trade date.
  - name: call_wall_strike
    type: double
    description: 'Strike price (R$) with highest call volume for this expiry. Note: heuristic based on volume concentration.'
  - name: call_wall_volume
    type: double
    description: Financial volume (R$) concentrated at the call wall strike.
  - name: put_wall_strike
    type: double
    description: 'Strike price (R$) with highest put volume for this expiry. Note: heuristic based on volume concentration.'
  - name: put_wall_volume
    type: double
    description: Financial volume (R$) concentrated at the put wall strike.
  - name: call_wall_dominance
    type: double
    description: Ratio of call wall volume to total expiry volume. Indicates how crowded the wall is.
  - name: put_wall_dominance
    type: double
    description: Ratio of put wall volume to total expiry volume.
  - name: dist_to_call_wall
    type: double
    description: Percentage distance from spot price to the call wall. Small values suggest price may be testing the wall.
  - name: dist_to_put_wall
    type: double
    description: Percentage distance from spot price to the put wall.

@bruin */

WITH underlying_prices AS (
    -- Get the close price of the underlying stocks (most liquid class)
    SELECT 
        refdate,
        underlying_ticker,
        close_price as spot_price
    FROM staging.stg_b3_cotahist_all
    WHERE market_type = '010' -- Standard Equities (Lote Padrão)
    QUALIFY ROW_NUMBER() OVER (PARTITION BY refdate, underlying_ticker ORDER BY financial_volume DESC) = 1
),

strike_volumes AS (
    -- Aggregate volume by strike and type
    SELECT 
        refdate,
        underlying_ticker,
        maturity_date,
        option_type,
        strike_price,
        SUM(financial_volume) as strike_financial_volume,
        SUM(trade_count) as strike_trade_count,
        -- Total volume for the whole expiry to calculate dominance
        SUM(SUM(financial_volume)) OVER (PARTITION BY refdate, underlying_ticker, maturity_date) as total_expiry_volume
    FROM staging.stg_b3_options
    GROUP BY 1, 2, 3, 4, 5
),

ranked_walls AS (
    -- Find the top strike for CALL and PUT
    SELECT 
        *,
        ROW_NUMBER() OVER (
            PARTITION BY refdate, underlying_ticker, maturity_date, option_type 
            ORDER BY strike_financial_volume DESC
        ) as wall_rank
    FROM strike_volumes
)

SELECT 
    w.refdate as trade_date,
    w.underlying_ticker,
    w.maturity_date as expiration_date,
    u.spot_price,
    -- Call Wall Details
    MAX(CASE WHEN option_type = 'CALL' AND wall_rank = 1 THEN strike_price END) as call_wall_strike,
    MAX(CASE WHEN option_type = 'CALL' AND wall_rank = 1 THEN strike_financial_volume END) as call_wall_volume,
    -- Put Wall Details
    MAX(CASE WHEN option_type = 'PUT' AND wall_rank = 1 THEN strike_price END) as put_wall_strike,
    MAX(CASE WHEN option_type = 'PUT' AND wall_rank = 1 THEN strike_financial_volume END) as put_wall_volume,
    -- Calculated Metrics
    ROUND(MAX(CASE WHEN option_type = 'CALL' AND wall_rank = 1 THEN strike_financial_volume END) / NULLIF(total_expiry_volume, 0), 3) as call_wall_dominance,
    ROUND(MAX(CASE WHEN option_type = 'PUT' AND wall_rank = 1 THEN strike_financial_volume END) / NULLIF(total_expiry_volume, 0), 3) as put_wall_dominance,
    -- Distance to spot
    ROUND((MAX(CASE WHEN option_type = 'CALL' AND wall_rank = 1 THEN strike_price END) / NULLIF(u.spot_price, 0)) - 1, 4) as dist_to_call_wall,
    ROUND((MAX(CASE WHEN option_type = 'PUT' AND wall_rank = 1 THEN strike_price END) / NULLIF(u.spot_price, 0)) - 1, 4) as dist_to_put_wall
FROM ranked_walls w
JOIN underlying_prices u ON w.refdate = u.refdate AND w.underlying_ticker = u.underlying_ticker
GROUP BY 1, 2, 3, 4, total_expiry_volume
HAVING call_wall_strike IS NOT NULL OR put_wall_strike IS NOT NULL
ORDER BY trade_date DESC, underlying_ticker ASC, expiration_date ASC
