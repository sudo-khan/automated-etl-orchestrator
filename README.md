# Production-Grade Automated ETL / ELT Orchestrator

[![Pipeline & Data Contract CI](https://github.com/sudo-khan/automated-etl-orchestrator/actions/workflows/ci.yml/badge.svg)](https://github.com/sudo-khan/automated-etl-orchestrator/actions/workflows/ci.yml)

## Overview
An automated, terminal-driven ETL/ELT pipeline ingesting messy multi-source feeds (CSV CRM + JSONL Billing), enforcing pre-load data contracts with dead-letter quarantine routing, loading a PostgreSQL staging-to-mart warehouse via idempotent upserts (`ON CONFLICT DO UPDATE`), and logging batch latency and audit metrics.

## Pipeline Stages
1. **Multi-Source Feed Generator (`src/generate_raw_feeds.py`):** Produces raw CRM (`data/raw/crm_customers.csv`) and Billing (`data/raw/billing_events.jsonl`) feeds with injected duplicate customer IDs, null regions, negative billing amounts, null dates, and orphaned foreign keys.
2. **Validation & Dead-Letter Quarantine (`src/run_etl_pipeline.py`):** Deduplicates CRM accounts, imputes null regions to `"Unknown"`, isolates invalid billing events to `data/quarantine/billing_quarantine.csv` with explicit semicolon-delimited reject reasons, and records batch metrics to `data/audit_metrics.csv` and `logs/etl_run.log`.
3. **PostgreSQL Staging-to-Mart Warehouse (`sql/etl_warehouse.sql`):** Defines `stg_customers`, `stg_billing`, `pipeline_run_audit`, and updates `mart_customer_revenue` idempotently via `ON CONFLICT (customer_id) DO UPDATE`.
4. **Automated Data Contract Suite (`tests/test_etl_pipeline.py`):** Pytest assertions verifying deduplication, zero row loss (`valid + quarantined == raw`), referential integrity, and audit reconciliation.

## Tech Stack
* **Language:** Python 3.10+ (Pandas, NumPy)
* **Database:** PostgreSQL (`ON CONFLICT` idempotent upserts, relational constraints, indexing)
* **Quality & CI:** Pytest, GitHub Actions

## Repository Structure
```text
.
├── .github/workflows/ci.yml              # Automated pipeline & pytest CI
├── data/
│   ├── raw/
│   │   ├── crm_customers.csv             # Raw CRM feed (with nulls & duplicates)
│   │   └── billing_events.jsonl          # Raw JSONL billing stream
│   ├── quarantine/
│   │   └── billing_quarantine.csv        # Dead-letter records with reject reasons
│   ├── staging_customers.csv             # Deduplicated CRM staging output
│   ├── staging_billing.csv               # Validated billing staging output
│   └── audit_metrics.csv                 # Batch latency & row-count audit
├── sql/
│   └── etl_warehouse.sql                 # Staging/mart DDL & idempotent upsert SQL
├── src/
│   ├── generate_raw_feeds.py             # Messy multi-source feed simulator
│   └── run_etl_pipeline.py               # ETL orchestrator & quarantine router
├── tests/
│   └── test_etl_pipeline.py              # Pytest data contract assertions
├── requirements.txt
└── README.md
```

## How to Run Locally
```bash
git clone https://github.com/sudo-khan/automated-etl-orchestrator.git
cd automated-etl-orchestrator
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Generate raw messy feeds and execute the ETL pipeline
python src/generate_raw_feeds.py
python src/run_etl_pipeline.py

# 2. Run automated data-contract tests
pytest -v

# 3. (Optional) Execute staging DDL and idempotent mart upsert in PostgreSQL
psql -d <your_db> -f sql/etl_warehouse.sql
```
