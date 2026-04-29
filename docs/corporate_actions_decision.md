# Decision Memo: Corporate Actions Adjustment

**Status**: DEFERRED
**Project Phase**: Phase 3
**Owner**: Antigravity (Data Architect)

## Context
B3 COTAHIST data provides unadjusted historical prices and strike prices. Corporate actions (dividends, splits, bonuses) cause artificial jumps in price series and require strike adjustments to maintain historical consistency for Greeks and volatility calculations.

## Investigation Findings
1. **Source Complexity**: B3 corporate actions are published in separate files (e.g., `PROVENTOS`) with different layouts. Integrating this would require a new ingestion asset and a complex join/adjustment logic.
2. **Current Utility**: The current marts (PCR, Unusual Activity, Expiry Concentration) provide significant value even without corporate action adjustments, especially for short-term and cross-sectional analysis.
3. **Current Project Scope**: The primary goal is to provide a robust analytical foundation using the standard COTAHIST source. Adding a full corporate actions pipeline is a "Level 2" data engineering task that is deferred to ensure the stability of the core intelligence pipeline.

## Risks of Deferral
- **Historical Analysis**: Backtesting strategies across dividend dates will show incorrect "pnl" if unadjusted.
- **Volatility Calculations**: Standard deviation of returns will be skewed by dividend gaps.

## Recommendation
**Exclude from the initial public release.**
Focus on the analytical quality of the existing 6-year dataset and the "Unusual Activity" mart. Explicitly list "Corporate Actions Integration" as a high-priority item on the future roadmap in the README.

## Mitigation
We have added `isin` to the staging layer to facilitate future integration with corporate action events which are typically published by ISIN.
