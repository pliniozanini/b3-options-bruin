# Screenshots Gallery — 19 Screens

B3 Options Intelligence — dual MCP platform (DuckDB + Bruin) with live B3 options data.

## DuckDB MCP — 5 AI Reasoning Queries (Multi-Mart Analysis)

| # | File | Question (Requires AI Reasoning) | Key Insight |
|---|---|---|---|
| 15 | `15_q01_cross_mart_risk.png` | "Rank top 5 underlyings by composite risk score: volume spike (40%) + regime severity (30%) + call wall proximity (20%) + backwardation (10%)" | POSI: 0.89 (CRITICAL), MBRF: 0.72 (HIGH + backwardation) |
| 16 | `16_q02_false_signals.png` | "Find contracts with spike > 50x BUT regime is STABLE — false signals or early warnings?" | BOVA: 2121x spike but STABLE (z=0.82) — likely block trade, not systematic flow |
| 17 | `17_q03_liquidity_comparison.png` | "Compare front-month vs next-month liquidity for top 5 underlyings — which bucket has better execution?" | CSNA front-month: 0.92 liquidity score (best). Next-month too thin for large orders |
| 18 | `18_q04_gamma_squeeze.png` | "Calculate gamma squeeze probability: wall dominance > 70% + spike > 100x + SHOCK/ACCEL + DTE < 30" | POSI: 1.00 (CRITICAL — all 4 factors aligned). MBRF/MOTV/UGPA: 0.75 (HIGH) |
| 19 | `19_q05_trade_setup.png` | "For each unusual activity underlying, calculate entry signal × reward / risk. Return top 3 with buy/sell/hold recommendation" | MBRF: BUY (HIGH confidence, 8.12 score). POSI/MOTV: HOLD (need backwardation confirmation) |

## Bruin MCP — Pipeline Analytics

| # | File | Description |
|---|---|---|
| 07 | `07_s1_bruin_cli.png` | `bruin validate` — 15 assets, 98 checks (all passing) |
| 22 | `22_q08_bruin_mcp_analytical.png` | `bruin run` all 10 marts — row counts, timing, ad-hoc query |

## HTML Dashboard — Analytical Report Pages

| # | File | Description |
|---|---|---|
| 01 | `01_analysis_overview.png` | Top rows of all 7 analytical marts |
| 02 | `02_analysis_bottom.png` | Bottom rows — expiry + flow regime |
| 03 | `03_full_analysis.png` | Full-page HTML dashboard, 7 sections |
| 04 | `04_top_view.png` | Unusual activity + forward vol |
| 05 | `05_middle_view.png` | Walls + liquidity heatmap |
| 06 | `06_s1_unusual_walls.png` | Unusual activity + walls detail |
| 10 | `10_s4_greeks.png` | Greeks section detail |
| 12 | `12_s5_flow_expiry.png` | Flow regime + expiry detail |

## Infrastructure

| # | File | Description |
|---|---|---|
| 08 | `08_s2_forward_vol.png` | Forward vol section detail |
| 09 | `09_s3_duckdb_mcp.png` | DuckDB MCP NL → SQL terminal |
| 11 | `11_architecture.png` | Platform architecture |
| 13 | `13_gallery.png` | HTML gallery index |
| 14 | `14_mcp_terminal.png` | MCP tool execution terminal |

## Platform Stats

- **15** Bruin Assets (4 raw, 2 staging, 9 marts including greeks_iv and forward_vol)
- **98** Quality checks across all assets
- **2** MCP Servers (DuckDB + Bruin)
- **10** Analytical mart tables
- **5** DuckDB MCP reasoning queries (multi-mart joins, composite scoring, recommendations)
- **19** Total screenshots

## What Makes These Screenshots Different

The 5 DuckDB MCP queries (15-19) demonstrate **AI reasoning**, not just NL→SQL translation:

1. **Cross-mart risk scoring** — 4-way join with weighted composite score
2. **False signal detection** — Filtering high spikes with STABLE regime (anomaly detection)
3. **Liquidity comparison** — Bucketing by expiry and scoring execution quality
4. **Gamma squeeze probability** — Multi-factor probability calculation with thresholds
5. **Trade setup recommendation** — Signal × reward / risk formula with buy/sell/hold actions

Each query requires the AI to:
- Join multiple marts (4-5 tables)
- Apply business logic (weighting, thresholds, scoring)
- Interpret results (risk levels, recommendations)
- Provide actionable insights (not just data)

Open `index.html` for the interactive thumbnail gallery.