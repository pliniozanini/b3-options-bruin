# B3 COTAHIST Data Source Details

This document provides technical details about the B3 (Brazilian Stock Exchange) COTAHIST source data used in this pipeline.

## Source URL Pattern
B3 annual historical data ZIP files follow a standard naming convention:
`COTAHIST_AXXXX.ZIP` (where XXXX is the year).

Daily files follow:
`COTAHIST_DYYYYMMDD.ZIP`

## Data Format
The internal file is a fixed-width (FWF) text file (`.TXT`) encoded in ISO-8859-1.

## Record Types
The file consists of three main record types:
- **00**: Header (File metadata)
- **01**: Detail (Price and trade data for each instrument)
- **99**: Trailer (Record count and checksum)

## Key Fields Extracted
Our Python ingestion layer (`assets/raw/`) extracts the following core fields from the "Detail" (01) records:

| Field Name | Type | Description |
|------------|------|-------------|
| Trade Date | DATE | The date of the trading session |
| BDI Code | STRING | Classification of the instrument (e.g., 02 for standard, 12 for options) |
| Ticker Symbol| STRING | The ticker (e.g., PETR4, PETRE123) |
| Market Type | STRING | 010 (Equities), 070 (Call Options), 080 (Put Options) |
| Price (Open, High, Low, Close) | FLOAT | Session prices (adjusted by 100 in source) |
| Strike Price | FLOAT | The strike price of the option |
| Expiration Date | DATE | Maturity date of the option |
| ISIN | STRING | International Securities Identification Number |

## Option Identification Heuristics
Instruments are classified as options based on:
1. **Market Type**: 070 (Call) or 080 (Put).
2. **Ticker Suffix**: Standard B3 ticker patterns (e.g., PETR followed by a month letter and strike).
3. **BDI Code**: Typically 12 for listed options.

The staging layer (`assets/staging/stg_b3_options.sql`) centralizes this classification logic to ensure consistency across all analytical marts.
