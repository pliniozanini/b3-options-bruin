/* @bruin

name: marts.mart_option_liquidity_surface
type: duckdb.sql
description: 'Answers: which parts of the option chain (by maturity and moneyness) have the most active liquidity and two-sided quotes? Used to find actionable execution zones.'
tags:
  - options
  - liquidity
  - moneyness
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
  - name: expiry_bucket
    type: varchar
    description: Classification by days to expiration (e.g., FRONT, NEAR, MID, FAR). Helps identify term structure of liquidity.
  - name: moneyness_bucket
    type: varchar
    description: Classification by strike/spot ratio (e.g., ATM, OTM/ITM). Helps identify which strikes are most active.
  - name: active_series
    type: integer
    description: Number of distinct option series in this expiry and moneyness bucket.
  - name: total_financial_volume
    type: double
    description: Total financial volume (R$) in the bucket. Indicates where real money is flowing.
  - name: total_trades
    type: integer
    description: Total number of trades in the bucket.
  - name: quote_presence_rate
    type: double
    description: Ratio of series with both bid and ask prices present. Higher values indicate more actionable liquidity.

@bruin */

WITH underlying_prices AS (
    -- Get the most liquid stock class per ticker
    SELECT 
        refdate, 
        underlying_ticker, 
        close_price as spot_price
    FROM staging.stg_b3_cotahist_all 
    WHERE market_type = '010'
    QUALIFY ROW_NUMBER() OVER (PARTITION BY refdate, underlying_ticker ORDER BY financial_volume DESC) = 1
),

buckets AS (
    SELECT 
        o.refdate as trade_date,
        o.underlying_ticker,
        CASE 
            WHEN datediff('day', o.refdate, o.maturity_date) <= 5 THEN '1. FRONT (0-5d)'
            WHEN datediff('day', o.refdate, o.maturity_date) <= 20 THEN '2. NEAR (6-20d)'
            WHEN datediff('day', o.refdate, o.maturity_date) <= 60 THEN '3. MID (21-60d)'
            ELSE '4. FAR (60d+)'
        END as expiry_bucket,
        CASE 
            WHEN (o.strike_price / NULLIF(u.spot_price, 0)) < 0.90 THEN '1. DEEP OTM/ITM'
            WHEN (o.strike_price / NULLIF(u.spot_price, 0)) < 0.97 THEN '2. OTM/ITM'
            WHEN (o.strike_price / NULLIF(u.spot_price, 0)) < 1.03 THEN '3. ATM'
            WHEN (o.strike_price / NULLIF(u.spot_price, 0)) < 1.10 THEN '4. ITM/OTM'
            ELSE '5. DEEP ITM/OTM'
        END as moneyness_bucket,
        o.symbol,
        o.financial_volume,
        o.trade_count,
        CASE WHEN o.best_bid > 0 AND o.best_ask > 0 THEN 1 ELSE 0 END as is_two_sided
    FROM staging.stg_b3_options o
    JOIN underlying_prices u ON o.refdate = u.refdate AND o.underlying_ticker = u.underlying_ticker
)

SELECT 
    trade_date,
    underlying_ticker,
    expiry_bucket,
    moneyness_bucket,
    COUNT(DISTINCT symbol) as active_series,
    SUM(financial_volume) as total_financial_volume,
    SUM(trade_count) as total_trades,
    ROUND(SUM(is_two_sided)::FLOAT / NULLIF(COUNT(*), 0), 3) as quote_presence_rate
FROM buckets
GROUP BY 1, 2, 3, 4
ORDER BY trade_date DESC, underlying_ticker ASC, expiry_bucket ASC, moneyness_bucket ASC
