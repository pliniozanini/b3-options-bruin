# Greeks and Implied Volatility Surface Sample

## marts.mart_option_greeks

| trade_date | underlying_ticker | option_symbol | option_type | strike_price | implied_vol | delta | gamma | theta | vega | rho |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-05-06 00:00:00 | ABEV | ABEVE151 | CALL | 15.17 | 2.2291 | 0.4159 | 0.073080 | -0.0804 | 0.0093 | 0.001423 |
| 2026-05-06 00:00:00 | ABEV | ABEVE166 | CALL | 16.67 | 1.5973 | 0.2261 | 0.078638 | -0.0445 | 0.0072 | 0.000868 |
| 2026-05-06 00:00:00 | ABEV | ABEVE176 | CALL | 17.67 | 1.2408 | 0.0980 | 0.058195 | -0.0199 | 0.0041 | 0.000399 |
| 2026-05-06 00:00:00 | ABEV | ABEVE181 | CALL | 18.17 | 1.0632 | 0.0461 | 0.037935 | -0.0095 | 0.0023 | 0.000192 |
| 2026-05-06 00:00:00 | ABEV | ABEVE186 | CALL | 18.67 | 1.0505 | 0.0326 | 0.028972 | -0.0071 | 0.0017 | 0.000137 |

## marts.mart_option_forward_vol

| trade_date | underlying_ticker | expiry_near | expiry_far | iv_near | iv_far | forward_vol | iv_term_structure |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-05-06 00:00:00 | AZZA | 2026-06-19 00:00:00 | 2026-07-17 00:00:00 | 0.3642 | 0.3370 | 0.2892 | backwardation |
| 2026-05-06 00:00:00 | BBAS | 2026-05-29 00:00:00 | 2026-06-19 00:00:00 | 0.2686 | 0.2417 | 0.2082 | backwardation |
| 2026-05-06 00:00:00 | BBAS | 2026-06-19 00:00:00 | 2026-07-17 00:00:00 | 0.1875 | 0.4792 | 0.7317 | contango |
| 2026-05-06 00:00:00 | BRAV | 2026-06-19 00:00:00 | 2026-07-17 00:00:00 | 0.2771 | 0.3060 | 0.3466 | contango |
| 2026-05-06 00:00:00 | CMIG | 2026-06-19 00:00:00 | 2026-07-17 00:00:00 | 0.1578 | 0.1481 | 0.1314 | backwardation |

*Values are illustrative. Actual outputs depend on the trading session loaded.
