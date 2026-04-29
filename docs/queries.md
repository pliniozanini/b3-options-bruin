# Structured Query Reference

This document provides a catalog of production-ready queries for monitoring the B3 options market. Every query is designed to work across the full historical depth available in the `marts` layer.

***

### Query 1 — Latest unusual contracts

**Purpose:** Find contracts whose financial volume or trade count is significantly above their trailing baseline.
**When to use it:** First thing in the morning scan to identify any contract-level anomalies from the previous session.
**Mart used:** `marts.mart_option_unusual_activity`

```sql
SELECT
    trade_date,
    underlying_ticker,
    option_symbol,
    option_type,
    expiration_date,
    strike_price,
    financial_volume,
    trade_count,
    volume_spike_factor,
    trade_spike_factor
FROM marts.mart_option_unusual_activity
ORDER BY trade_date DESC, volume_spike_factor DESC, trade_spike_factor DESC
LIMIT 30;
```
**How to interpret:** High volume_spike_factor values (above 3–5×) indicate contracts that traded well above their baseline. Cross-reference against underlying_ticker to identify whether the activity is concentrated in one name or broad.

***

### Query 2 — Unusual activity for one underlying

**Purpose:** Check whether a specific name has concentrated contract-level anomalies.
**When to use it:** When a name appears in the aggregate unusual activity scan and you need to see which specific contracts are driving the signal.
**Mart used:** `marts.mart_option_unusual_activity`

```sql
SELECT
    trade_date,
    option_symbol,
    option_type,
    expiration_date,
    strike_price,
    financial_volume,
    trade_count,
    volume_spike_factor,
    trade_spike_factor
FROM marts.mart_option_unusual_activity
WHERE underlying_ticker = 'PETR4'
ORDER BY trade_date DESC, volume_spike_factor DESC
LIMIT 30;
```
**How to interpret:** Look for clustering of unusual activity in a single expiry or a single option_type. Widespread anomalies across multiple strikes suggest a broad information event; a single-strike spike is more likely a specific flow.

***

### Query 3 — Underlyings with strongest option flow

**Purpose:** Rank all underlyings by total option financial volume and active series count.
**When to use it:** As the first step of the morning scan to understand which names are the most active and where to focus attention.
**Mart used:** `marts.mart_underlying_daily`

```sql
SELECT
    trade_date,
    underlying_ticker,
    active_series_count,
    total_financial_volume,
    total_trades,
    total_traded_quantity
FROM marts.mart_underlying_daily
ORDER BY trade_date DESC, total_financial_volume DESC
LIMIT 25;
```
**How to interpret:** The top five to ten names account for the large majority of options activity on B3. This list defines the monitoring universe for the rest of the morning scan.

***

### Query 4 — Underlyings with biggest volume spike

**Purpose:** Identify names where total option activity is high relative to trailing average, not just high in absolute terms.
**When to use it:** After the absolute volume scan, to catch names that are not normally active but spiked in the prior session.
**Mart used:** `marts.mart_underlying_daily`

```sql
SELECT
    trade_date,
    underlying_ticker,
    total_financial_volume,
    composite_volume_spike,
    active_series_count,
    nearest_expiration_date
FROM marts.mart_underlying_daily
WHERE composite_volume_spike IS NOT NULL
ORDER BY trade_date DESC, composite_volume_spike DESC
LIMIT 25;
```
**How to interpret:** composite_volume_spike is the ratio of total underlying option volume versus its 10-day trailing average. Values above 2× are notable; above 5× are strong signals worth investigating further.

***

### Query 5 — Put-call pressure shifts

**Purpose:** Surface names with unusual bearish or bullish skew in current option flow.
**When to use it:** To identify whether aggregate options flow is directionally skewed for any name on a given day.
**Mart used:** `marts.mart_underlying_daily`

```sql
SELECT
    trade_date,
    underlying_ticker,
    put_volume,
    call_volume,
    pcr_volume,
    pcr_volatility_divergence,
    total_financial_volume
FROM marts.mart_underlying_daily
WHERE pcr_volume IS NOT NULL
ORDER BY trade_date DESC, pcr_volatility_divergence DESC
LIMIT 25;
```
**How to interpret:** pcr_volatility_divergence is the ratio of current PCR versus its 10-day trailing average. High values indicate a sudden bearish shift. Combine with composite_volume_spike to distinguish between directional flow and general activity increases.

***

### Query 6 — Front-expiry concentration across names

**Purpose:** See which underlyings are most concentrated in the nearest maturity bucket.
**When to use it:** In the days approaching a standard B3 expiry to identify which names have the most rollover pressure or front-month crowding.
**Mart used:** `marts.mart_expiry_daily`

```sql
SELECT
    trade_date,
    underlying_ticker,
    expiration_date,
    days_to_expiration,
    option_series_count,
    total_financial_volume,
    total_trade_count
FROM marts.mart_expiry_daily
ORDER BY trade_date DESC, days_to_expiration ASC, total_financial_volume DESC
LIMIT 40;
```
**How to interpret:** Names with days_to_expiration below 10 and high total_financial_volume may be experiencing rollover or expiry-driven activity. Compare option_series_count to detect whether activity is broad or single-series.

***

### Query 7 — Expiry concentration for one underlying

**Purpose:** Inspect rollover pressure or front-month crowding in a single name across all its maturities.
**When to use it:** As a drilldown after Query 6 for names where expiry concentration is notable.
**Mart used:** `marts.mart_expiry_daily`

```sql
SELECT
    trade_date,
    underlying_ticker,
    expiration_date,
    days_to_expiration,
    option_series_count,
    call_series_count,
    put_series_count,
    total_financial_volume,
    total_trade_count,
    max_contract_volume
FROM marts.mart_expiry_daily
WHERE underlying_ticker = 'VALE3'
ORDER BY trade_date DESC, expiration_date ASC;
```
**How to interpret:** The shape of financial volume across maturities reveals whether activity is short-dated speculation or longer-dated positioning. max_contract_volume flags whether one contract is dominating a given expiry.

***

### Query 8 — Best liquidity zones in the chain

**Purpose:** Find the parts of the chain where execution is more realistic, by expiry bucket and moneyness.
**When to use it:** When evaluating whether a specific monitoring signal is actionable given current liquidity conditions.
**Mart used:** `marts.mart_option_liquidity_surface`

```sql
SELECT
    trade_date,
    underlying_ticker,
    expiry_bucket,
    moneyness_bucket,
    active_series,
    total_financial_volume,
    total_trades,
    quote_presence_rate
FROM marts.mart_option_liquidity_surface
ORDER BY trade_date DESC, total_financial_volume DESC, quote_presence_rate DESC
LIMIT 40;
```
**How to interpret:** High quote_presence_rate combined with high total_financial_volume identifies the most actionable zones. FRONT expiry and ATM or near-the-money buckets typically dominate. Low quote_presence_rate in an otherwise active bucket signals wide spreads or single-side quotes.

***

### Query 9 — Liquidity surface for one underlying

**Purpose:** See the full chain structure for a single name: where liquidity is concentrated by expiry and moneyness.
**When to use it:** Before taking any position or making a recommendation on a name where options are part of the thesis.
**Mart used:** `marts.mart_option_liquidity_surface`

```sql
SELECT
    trade_date,
    expiry_bucket,
    moneyness_bucket,
    active_series,
    total_financial_volume,
    total_trades,
    quote_presence_rate
FROM marts.mart_option_liquidity_surface
WHERE underlying_ticker = 'ITUB4'
ORDER BY trade_date DESC, expiry_bucket, moneyness_bucket;
```
**How to interpret:** A healthy chain shows liquidity at multiple expiry buckets and at least a few moneyness zones. A chain concentrated only in FRONT ATM is thin and execution-sensitive outside that zone.

***

### Query 10 — Flow regime scan

**Purpose:** Classify all underlyings by rolling options-flow regime and spot recent regime changes.
**When to use it:** As a weekly or session-level context layer to understand whether activity in a name is elevated, declining, or stable versus its own history.
**Mart used:** `marts.mart_option_flow_regime`

```sql
SELECT
    trade_date,
    underlying_ticker,
    regime_label,
    total_volume,
    total_trades,
    pcr_financial
FROM marts.mart_option_flow_regime
ORDER BY trade_date DESC, total_volume DESC
LIMIT 30;
```
**How to interpret:** Use the regime classification to contextualize unusual activity signals. A spike in a name with a historically low-activity regime is more notable than a spike in a consistently active name.

***

### Query 11 — Strike ladder for one underlying

**Purpose:** Show where volume is concentrated across strikes for a single name by expiry.
**When to use it:** When investigating whether option flow at a specific name suggests directional positioning or hedging around a particular strike.
**Mart used:** `marts.mart_option_strike_ladder`

```sql
SELECT
    trade_date,
    underlying_ticker,
    expiration_date,
    strike_price,
    financial_volume,
    trade_count,
    strike_volume_share
FROM marts.mart_option_strike_ladder
WHERE underlying_ticker = 'PETR4'
ORDER BY trade_date DESC, expiration_date ASC, strike_price ASC;
```
**How to interpret:** Clustering of call volume at strikes above current spot suggests call spread or upside positioning. Clustering of put volume below spot suggests hedging or downside positioning. Symmetric clustering around ATM often indicates volatility-driven activity rather than directional flow.

***

### Query 12 — Dominant walls

**Purpose:** Highlight the dominant call and put strikes by expiry and measure their distance from the current underlying spot price.
**When to use it:** For names where options positioning may be influencing price discovery, or to identify technical levels that market participants appear to be defending or targeting.
**Mart used:** `marts.mart_option_walls`

```sql
SELECT
    trade_date,
    underlying_ticker,
    expiration_date,
    call_wall_strike,
    put_wall_strike,
    dist_to_call_wall,
    dist_to_put_wall,
    call_wall_volume,
    put_wall_volume
FROM marts.mart_option_walls
ORDER BY trade_date DESC, expiration_date ASC, underlying_ticker;
```
**How to interpret:** Dominant strikes close to spot (low dist_to_call_wall or dist_to_put_wall) with high financial volume may act as short-term resistance or support levels. Note that this is a heuristic based on volume concentration, not a directional prediction.

***

### Query 13 — Most active contracts overall

**Purpose:** Get a contract-level leaderboard for the most recent session.
**When to use it:** For a complete picture of which specific contracts traded the most, independent of unusual-activity filtering.
**Mart used:** `marts.mart_option_daily`

```sql
SELECT
    trade_date,
    underlying_ticker,
    option_symbol,
    option_type,
    expiration_date,
    strike_price,
    financial_volume,
    trade_count,
    traded_quantity,
    best_bid,
    best_ask
FROM marts.mart_option_daily
ORDER BY trade_date DESC, financial_volume DESC
LIMIT 50;
```
**How to interpret:** This is the raw activity ranking. Cross-reference with mart_option_unusual_activity to distinguish structurally active contracts (always high volume) from genuinely unusual ones (spike versus baseline).

***

### Query 14 — Contracts with two-sided quotes

**Purpose:** Focus on contracts with both bid and ask present, as a proxy for more actionable monitoring candidates.
**When to use it:** When filtering the daily contract list to those where execution or monitoring is most practically relevant.
**Mart used:** `marts.mart_option_daily`

```sql
SELECT
    trade_date,
    underlying_ticker,
    option_symbol,
    option_type,
    expiration_date,
    strike_price,
    best_bid,
    best_ask,
    financial_volume,
    trade_count
FROM marts.mart_option_daily
WHERE best_bid IS NOT NULL
  AND best_ask IS NOT NULL
ORDER BY trade_date DESC, financial_volume DESC
LIMIT 50;
```
**How to interpret:** Two-sided quotes are a necessary (not sufficient) condition for actionability. Combine with financial_volume and trade_count to build a practical shortlist.

***

### Query 15 — Morning scan sequence

**Purpose:** Define a standard multi-step sequence for the daily prior-session review.
**When to use it:** Every trading morning before market open, in the order below.

**Step 1 — Rank names by absolute option volume:**
```sql
SELECT trade_date, underlying_ticker, total_financial_volume, active_series_count
FROM marts.mart_underlying_daily
ORDER BY trade_date DESC, total_financial_volume DESC
LIMIT 10;
```

**Step 2 — Rank names by volume spike:**
```sql
SELECT trade_date, underlying_ticker, total_financial_volume, composite_volume_spike
FROM marts.mart_underlying_daily
WHERE composite_volume_spike IS NOT NULL
ORDER BY trade_date DESC, composite_volume_spike DESC
LIMIT 10;
```

**Step 3 — Top unusual contracts across all names:**
```sql
SELECT trade_date, underlying_ticker, option_symbol, option_type, expiration_date,
       strike_price, financial_volume, volume_spike_factor
FROM marts.mart_option_unusual_activity
ORDER BY trade_date DESC, volume_spike_factor DESC
LIMIT 20;
```

**Step 4 — Liquidity surface for the top name from Step 1:**
```sql
SELECT trade_date, expiry_bucket, moneyness_bucket, active_series,
       total_financial_volume, quote_presence_rate
FROM marts.mart_option_liquidity_surface
WHERE underlying_ticker = '<TOP_NAME_FROM_STEP_1>'
ORDER BY trade_date DESC, expiry_bucket, moneyness_bucket;
```

**Step 5 — Walls for the top name from Step 2:**
```sql
SELECT trade_date, expiration_date, call_wall_strike, put_wall_strike,
       dist_to_call_wall, dist_to_put_wall,
       call_wall_volume, put_wall_volume
FROM marts.mart_option_walls
WHERE underlying_ticker = '<TOP_NAME_FROM_STEP_2>'
ORDER BY trade_date DESC, expiration_date ASC;
```

**How to interpret:** Run steps 1–3 to build the watchlist for the day. Run steps 4–5 for the two or three names that appear in both the absolute volume list and the spike list.
