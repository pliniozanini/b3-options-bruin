# Pipeline Architecture

This document describes the end-to-end flow and technical choices for the B3 Options Intelligence pipeline.

## Data Flow

The pipeline follows a classic ELT pattern, organized into three distinct layers:

```mermaid
graph LR
    Source[B3 COTAHIST] --> Raw[Raw Layer]
    Raw --> Staging[Staging Layer]
    Staging --> Marts[Mart Layer]
```

### 1. Raw Layer (`assets/raw/`)
**Responsibility**: Ingestion and parsing of source files.
- **Tech**: Python 3.11 + `pandas`.
- **Logic**: Downloads fixed-width (FWF) historical files from B3, parses them using specific record layouts, and loads them into DuckDB tables.
- **Why Python?**: Fixed-width parsing with record-type logic (Header, Detail, Trailer) is complex and brittle in SQL. Python's `pandas.read_fwf` provides the necessary precision and performance for this stage.

### 2. Staging Layer (`assets/staging/`)
**Responsibility**: Normalization and canonicalization.
- **Tech**: SQL (DuckDB).
- **Logic**: Merges yearly and daily sources, deduplicates records, and applies standard business logic (e.g., identifying standard options, calculating days to maturity).
- **Why SQL?**: Once data is structured, SQL is the most efficient and readable way to express relational transformations and deduplication logic.

### 3. Mart Layer (`assets/marts/`)
**Responsibility**: Analytical outputs for end-users.
- **Tech**: SQL (DuckDB).
- **Logic**: Aggregates data into meaningful objects like Put/Call Ratios, Unusual Activity spikes, and Liquidity Surfaces.
- **Why SQL?**: Allows for complex analytical window functions and joins while keeping the logic transparent and easy to audit.

## Orchestration: Bruin

We use **Bruin** to orchestrate the entire pipeline. Bruin provides:
- **Dependency Management**: Automatically detects dependencies between Python and SQL assets.
- **Data Quality Checks**: Integrated checks (not null, unique, etc.) ensure data integrity at every step.
- **Environment Isolation**: Easy switching between local development and production-like environments.

## Storage: DuckDB

**DuckDB** is the default backend for this project.
- **Performance**: Optimized for analytical queries (OLAP) on local machines.
- **Simplicity**: No server setup required; data is stored in a single `local.duckdb` file.
- **Compatibility**: Standard SQL support and deep integration with Python.
