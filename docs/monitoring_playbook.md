# Options Monitoring Playbook

## Overview
This playbook defines a repeatable daily process for monitoring the Brazilian listed options market using the B3 Options Intelligence pipeline. It is designed to be used each morning after the daily data ingestion completes, providing a structured workflow for identifying unusual activity and liquidity shifts.

## Prerequisites
Before starting the daily scan, ensure that:
1. The pipeline has executed successfully (`bruin run .`).
2. The local DuckDB file (`data/local.duckdb`) is updated.
3. The most recent `trade_date` in the marts matches the expected B3 trading session (usually the prior business day).

## Daily Scan Sequence

1.  **Rank Underlyings by Absolute Volume**: Identify the most active names in the market. Look for the top 5-10 underlyings that account for the bulk of the day's financial volume to define your monitoring universe.
2.  **Identify Volume Spikes**: Look for names where the aggregate option volume is significantly higher than its 10-day trailing average. Focus on names with a `composite_volume_spike` above 2.0x.
3.  **Screen for Unusual Contracts**: Scan for specific option contracts (individual strikes and expiries) that show abnormal volume or trade counts. High `volume_spike_factor` values identify potential informed flow or concentrated positioning.
4.  **Inspect Liquidity Surface**: For the most active names identified in Step 1, review the liquidity surface to find actionable zones. Look for high `quote_presence_rate` combined with high volume to identify strikes where execution is most realistic.
5.  **Review Walls and Positioning**: For names with significant volume spikes, check the `mart_option_walls` to identify where the largest call and put "walls" are sitting. Note the distance of these walls from the current spot price.

## Escalation Signals

The following conditions warrant immediate additional investigation:
*   **Dual-Signal Match**: A name appears in both the absolute volume top 10 and the volume spike top 10 on the same day.
*   **PCR-Volume Divergence**: A name's `pcr_volatility_divergence` exceeds 2.0x (sudden bearish/bullish shift) while its `composite_volume_spike` is also elevated.
*   **Front-Month Concentration**: Unusual activity is concentrated in a single strike and expiry, especially when `days_to_expiration` is below 5.
*   **Wall Proximity**: A dominant wall strike (Call or Put) is within 1-2% of the current spot price for a liquid underlying.

## Limitations Reminder
All outputs from this pipeline are based on end-of-day (EOD) data and unadjusted historical prices. The system does not provide implied volatility, Greeks, or real-time intraday data. These results are monitoring signals intended for analytical context and do not constitute investment recommendations or execution advice.
