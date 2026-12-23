# Production-Grade Automated ETL / ELT Orchestrator

## Overview
An automated, terminal-driven ETL/ELT pipeline ingesting messy multi-source feeds (CSV CRM + JSONL Billing), enforcing pre-load data contracts with dead-letter quarantine routing, loading a PostgreSQL staging-to-mart warehouse via idempotent upserts (`ON CONFLICT DO UPDATE`), and logging batch latency/audit metrics.

## Pipeline Stages
1. **Multi-Source Feed Generator (`src/generate_raw_feeds.py`):** Produces raw CRM and Billing feeds with injected duplicates, nulls, negative amounts, and orphaned foreign keys.
2. **Validation & Quarantine (`src/run_etl_pipeline.py`):** Deduplicates CRM accounts, fills null regions, isolates invalid billing events to `data/quarantine/billing_quarantine.csv` with explicit reject reasons, and logs run metrics to `logs/etl_run.log` and `data/audit_metrics.csv`.
3. **PostgreSQL Warehouse (`sql/etl_warehouse.sql`):** Builds `stg_customers`, `stg_billing`, `pipeline_run_audit`, and updates `mart_customer_revenue` idempotently.
