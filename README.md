# B3 Options Intelligence

A Bruin-powered end-of-day pipeline that transforms B3 COTAHIST files into ready-to-use monitoring marts for Brazilian listed options.

## What this solves
Working with B3 options data is notoriously difficult due to compressed fixed-width files, exchange-specific parsing rules, and the lack of a ready-to-use format for analytics. This pipeline automates the ingestion and modeling of COTAHIST files, delivering standardized, deduplicated, and enriched marts for professional options monitoring.

## Who this is for
This project is designed for:
*   **Options Traders** who need a quick, reliable way to screen for unusual activity before the open.
*   **Equity Analysts** monitoring positioning shifts in top Brazilian underlyings.
*   **Portfolio Managers** tracking expiry concentration and rollover pressure.
*   **Data Teams** at Brazilian asset managers requiring a clean foundational layer for market analytics.

## Use cases
*   **Prior-session review before market open**: Quickly scan the most active names and contracts from the previous session.
*   **Unusual activity screening across the full chain**: Identify contracts with volume or trade count spikes relative to their trailing baseline.
*   **Expiry concentration and rollover pressure monitoring**: Track volume distribution across expiries to identify crowded maturities.
*   **Liquidity surface mapping to identify actionable strikes**: Locate the most liquid parts of the chain by maturity and moneyness.
*   **Strike concentration and wall analysis for specific underlyings**: Identify dominant call/put strikes and their proximity to spot price.

## Architecture
```text
[B3 COTAHIST Files] ──> [Python Ingestion] ──> [Raw Layer (DuckDB)]
                                │                     │
                                │                     ▼
                        [Bruin Orchestration] ──> [SQL Modeling (DuckDB)]
                                │                     │
                                │                     ▼
                                └─────────────> [Analytical Marts] ──> [DuckDB MCP + Bruin MCP for AI Analysis]
```
The pipeline uses **Bruin** for orchestration, **Python** for idempotent ingestion, **SQL** for analytical modeling, and **DuckDB** as the local-first analytical backend.

## Quick start
1.  **Install dependencies**:
    ```bash
    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    ```
2.  **Validate the pipeline**:
    ```bash
    bruin validate .
    ```
3.  **Run the full pipeline**:
    ```bash
    bruin run .
    ```
3b.  **Setup AI analysis tools (optional but recommended)**:
    The pipeline includes a DuckDB MCP server for natural-language analytics.
    ```bash
    chmod +x scripts/setup_mcp.sh
    ./scripts/setup_mcp.sh
    ```
    Restart your AI assistant for the MCP to take effect.
4.  **Run a single mart**:
    ```bash
    bruin run assets/marts/mart_option_unusual_activity.sql
    ```
5.  **Explore the results in DuckDB**:
    ```bash
    duckdb data/local.duckdb
    D SELECT * FROM marts.mart_option_unusual_activity LIMIT 10;
    ```

## Utility scripts
The `scripts/` directory contains several helper scripts for pipeline management:
*   `run_local.sh`: Executes the full Bruin pipeline locally.
*   `backfill_historical.sh`: Automates the downloading and ingestion of historical annual COTAHIST files.
*   `setup_cron.sh`: Configures a local cron job for daily EOD data ingestion.
*   `validate_local.sh`: Runs local pipeline validation and data quality checks.
*   `export_monitoring_pack.sh`: Exports the most recent analytical results to CSV files under `output/monitoring/`.

## Run the dashboard
A built-in Streamlit application is available for visual exploration of the marts:
1.  **Install dashboard dependencies**:
    ```bash
    pip install -r requirements_app.txt
    ```
2.  **Launch the app**:
    ```bash
    streamlit run app.py
    ```

## Core marts
| Mart Name | What it answers | Key Fields |
| :--- | :--- | :--- |
| `mart_option_daily` | Granular daily contract-level activity. | `option_symbol`, `strike_price`, `financial_volume` |
| `mart_underlying_daily` | Aggregate activity and spikes by underlying. | `underlying_ticker`, `composite_volume_spike`, `pcr_volume` |
| `mart_expiry_daily` | Concentration by expiration date. | `expiration_date`, `days_to_expiration`, `total_financial_volume` |
| `mart_option_unusual_activity` | Flags contracts with significant volume/trade spikes. | `volume_spike_factor`, `trade_spike_factor` |
| `mart_option_liquidity_surface` | Identifies actionable zones by expiry/moneyness. | `expiry_bucket`, `moneyness_bucket`, `quote_presence_rate` |
| `mart_option_flow_regime` | Classifies activity relative to historical baseline. | `regime_label`, `vol_z_score`, `total_volume` |
| `mart_option_strike_ladder` | Shows volume distribution across strikes. | `strike_price`, `strike_volume_share` |
| `mart_option_walls` | Highlights dominant call and put strikes. | `call_wall_strike`, `put_wall_strike`, `dist_to_call_wall` |
| `mart_option_greeks_iv` | Black-Scholes Greeks and IV surface. | `implied_vol`, `delta`, `gamma`, `theta`, `vega`, `rho` |
| `mart_option_forward_vol` | Forward variance between adjacent expiries. | `forward_vol`, `iv_term_structure` |

## Daily monitoring workflow
1.  **Initialize**: Run the daily pipeline to ingest the most recent B3 COTAHIST file.
2.  **Screen**: Open the unusual activity mart to identify contracts with the highest volume spikes.
3.  **Contextualize**: Scan `mart_underlying_daily` for aggregate volume spikes and PCR shifts in top names.
4.  **Concentration**: Check `mart_expiry_daily` for front-month crowding or rollover pressure.
5.  **Actionability**: Inspect `mart_option_liquidity_surface` for the most liquid strikes in your watchlist names.
6.  **Positioning**: Review walls and strike ladders for specific underlyings to identify technical levels being targetted.

## Why Bruin
Bruin is the ideal fit for this project because it allows us to combine procedural Python ingestion with declarative SQL modeling in a single DAG.
*   **Python** handles the "messy" parts: downloading ZIPs, parsing fixed-width records, and ensuring idempotency.
*   **SQL** handles the analytical core: deduplication, classification, and complex aggregations.
*   **Orchestration & Metadata**: Bruin provides built-in dependency management and metadata support, making the pipeline easily understandable for both humans and AI tools.

## Data notes and limitations
*   Outputs are **End-of-Day (EOD)** and based on the prior session only.
*   Not suitable for intraday monitoring or execution decisions.
*   Prices and strikes are unadjusted for corporate actions.

## Roadmap
*   **Streamlit monitoring layer**: Simple UI for visual exploration.
*   **CI validation on push**: Automated pipeline checks via GitHub Actions.
*   **Corporate actions integration**: Adjusted prices and strikes.

## Sample output (`marts.mart_option_unusual_activity`)
| trade_date | underlying_ticker | option_symbol | option_type | expiration_date | strike_price | financial_volume | volume_spike_factor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2024-05-10 | PETR4 | PETRE350 | CALL | 2024-05-17 | 35.00 | 12,500,000.00 | 12.45 |
| 2024-05-10 | VALE3 | VALEP680 | PUT | 2024-05-17 | 68.00 | 8,200,000.00 | 8.12 |
| 2024-05-10 | ITUB4 | ITUBF270 | CALL | 2024-06-21 | 27.00 | 4,500,000.00 | 5.34 |
| 2024-05-10 | BBAS3 | BBASR550 | PUT | 2024-06-21 | 55.00 | 3,100,000.00 | 4.89 |

*Values are illustrative. Actual outputs depend on the trading session loaded.*

## License
MIT License. See LICENSE for details.
