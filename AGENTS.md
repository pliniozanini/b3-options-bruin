# AI Agent Guidelines

Welcome. This document explains the architecture, constraints, and working conventions for the **B3 Options Intelligence** repository.

The goal of this repository is to provide a clean, public, technically credible pipeline for transforming raw B3 COTAHIST data into useful analytical marts for the Brazilian listed options market.

This is a real applied data engineering project. Treat it as a reusable market-data pipeline, not as a demo script collection.

---

## 1. Project context

### Purpose

The project automates the ingestion, staging, and analytical modeling of B3 COTAHIST data with a focus on listed equity options.

The output is a set of reusable marts designed for:

- prior-session market review,
- unusual activity monitoring,
- liquidity and chain analysis,
- expiry concentration monitoring,
- and downstream BI or AI-assisted analysis.

### Core stack

- **Orchestrator:** Bruin CLI
- **Execution model:** Local pipeline with Python + SQL assets
- **Default analytical backend:** DuckDB
- **Languages:** Python 3.11 for ingestion, SQL for staging and marts

### Architectural principle

Use the right tool for each layer:

- **Python** for downloading files, handling ZIP archives, parsing fixed-width records, and idempotent raw ingestion.
- **SQL** for normalization, deduplication, classification, and analytical modeling.
- **Bruin** for orchestration, dependency management, checks, and metadata.

---

## 2. Repository structure

```text
assets/
  raw/
    raw_b3_cotahist_yearly.py
    raw_b3_cotahist_daily.py
  staging/
    stg_b3_cotahist_all.sql
    stg_b3_options.sql
  marts/
    mart_option_daily.sql
    mart_underlying_daily.sql
    mart_expiry_daily.sql
    mart_option_unusual_activity.sql
    mart_option_liquidity_surface.sql
    mart_option_flow_regime.sql
    mart_option_strike_ladder.sql
    mart_option_walls.sql

scripts/
docs/
data/                # local artifacts only; ignored by git
```

### Layer responsibilities

#### Raw layer
Responsible for downloading and parsing B3 COTAHIST source files into raw tables.

Rules:
- Always parse the fixed-width source using Python.
- Do not move fixed-width parsing into SQL.
- Keep ingestion idempotent.
- Preserve source traceability such as file name and ingestion timestamp.

#### Staging layer
Responsible for producing canonical, reusable records from the raw layer.

Rules:
- Merge yearly and daily sources cleanly.
- Deduplicate with deterministic logic.
- Keep option classification logic centralized here.
- Preserve the current underlying ticker heuristic unless explicitly instructed to change it.

#### Mart layer
Responsible for reusable business/analytical outputs.

Rules:
- A mart must represent a meaningful analytical object.
- Avoid creating marts that are just trivial filters of another mart.
- Prefer marts that reduce repeated computation or encode important market logic.

---

## 3. Data model conventions

### Naming

- Raw assets live in `raw.*`
- Staging assets live in `staging.*`
- Analytical outputs live in `marts.*`

Use explicit, descriptive names.

### Metadata

Every asset must start with a valid Bruin YAML header.

Include, where appropriate:
- `name`
- `type`
- `materialization`
- `depends`
- `columns`
- `checks`
- `description`

Descriptions should be clear and useful because they help both humans and AI tools understand the dataset.

### Checks

Add checks to high-trust fields such as:
- row identifiers,
- dates,
- symbols,
- core business keys,
- and important classification columns.

Typical checks:
- `not_null`
- `unique`
- accepted values where relevant

---

## 4. Raw ingestion rules

### Parsing

Use `pandas.read_fwf` for the B3 fixed-width source.

Do not replace raw parsing with SQL string slicing unless explicitly instructed.

### Idempotency

Use deterministic row identifiers and delete/reinsert logic where needed so reruns do not create duplicates.

### Lock handling

DuckDB lock contention can happen during repeated local runs.

When editing the raw Python layer:
- preserve or improve retry logic,
- do not remove lock handling without a strong reason,
- and keep the ingestion scripts safe for reruns.

### Source handling

Preserve support for:
- annual historical backfills,
- daily increments,
- source file provenance,
- and ingestion timestamps.

---

## 5. SQL modeling rules

### Dialect

Default SQL is written for DuckDB.

If asked to support multiple destinations, prefer maintainable abstractions and minimal duplication.

### Style

- Keep CTEs readable.
- Use descriptive names.
- Make window logic explicit.
- Keep one clear analytical purpose per mart.

### Current business logic to preserve

Unless explicitly instructed otherwise, preserve these decisions:

- Option classification is based on market type and ticker-pattern heuristics.
- `underlying_ticker` is derived from the current established prefix logic.
- The pipeline is focused on listed options analytics, not full derivatives coverage.
- Corporate actions adjustments are currently out of scope.

---

## 6. Scope boundaries

### In scope

- ingestion of B3 COTAHIST yearly and daily files,
- canonicalization of listed options data,
- analytical marts for liquidity, flow, expiry concentration, strike concentration, and unusual activity,
- metadata and checks,
- improvements that make the project more usable as a public reference implementation.

### Out of scope unless explicitly requested

- corporate actions adjustment,
- implied volatility or Greeks,
- broker integration,
- intraday/live data,
- execution automation,
- strategy backtesting claims based on unadjusted historical prices.

If any of these are added, they should be treated as a clearly defined new phase.

---

## 7. Public-repo expectations

This repository is intended to be public and useful.

When making changes:
- prefer clarity over cleverness,
- prefer clean structure over rushed additions,
- and preserve the tone of a serious engineering project.

Avoid language that frames the repository as only a challenge entry, demo toy, or one-off experiment.

Documentation should present the project as:
- useful,
- reproducible,
- technically honest,
- and extensible.

---

## 8. Change guidelines

Before modifying the codebase:

1. Understand which layer the change belongs to.
2. Check whether the requested change belongs in raw, staging, or marts.
3. Prefer small diffs.
4. Do not silently change foundational heuristics.
5. Keep the repo runnable after each meaningful change.

### When adding new marts

A new mart should usually satisfy at least one of these:
- aggregates repeated heavy logic,
- creates a reusable monitoring object,
- encodes a stable risk or trading concept,
- or improves downstream BI/AI usability.

Avoid materializing something that is just:
- a thin filter,
- a renamed projection,
- or a one-off exploratory query.

---

## 9. Validation workflow

Before considering a task complete:

### Activate environment

```bash
source .venv/bin/activate
```

### Validate pipeline

```bash
bruin validate .
```

### Run pipeline

```bash
bruin run .
```

### Run a specific asset

```bash
bruin run assets/marts/mart_option_unusual_activity.sql
```

### Inspect local DuckDB objects

```bash
duckdb data/local.duckdb -c "SHOW TABLES;"
```

If a change affects multiple marts, validate both structure and outputs.

---

## 10. Documentation expectations

When a change affects user-facing behavior, update the relevant docs.

Typical places:
- `README.md` for project framing and usage,
- `docs/` for design decisions and implementation notes,
- asset metadata for analytical meaning and AI readability.

Keep documentation aligned with the actual code. Do not advertise marts or features that do not exist in the repository.

---

## 11. Interaction style

When proposing changes:

- explain the reasoning clearly,
- note tradeoffs when relevant,
- and distinguish between implemented behavior and future ideas.

When uncertain:
- ask before changing foundational assumptions,
- especially around symbol logic, market classification, or intended use.

The default bias should be toward safe, reversible, verifiable changes.