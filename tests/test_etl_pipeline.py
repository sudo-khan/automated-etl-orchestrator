import json
from pathlib import Path
import pandas as pd


def test_staging_customers_deduplicated_and_non_null():
    df_crm = pd.read_csv("data/staging_customers.csv")
    assert len(df_crm) == 500, "Expected 500 unique customers after deduplication."
    assert df_crm["customer_id"].is_unique, "Duplicate customer_id in staging_customers."
    assert df_crm["region"].isna().sum() == 0, "Null region values remaining after imputation."


def test_billing_contracts_and_quarantine_reconciliation():
    with open("data/raw/billing_events.jsonl", encoding="utf-8") as f:
        raw_count = sum(1 for _ in f)

    df_crm = pd.read_csv("data/staging_customers.csv")
    df_valid = pd.read_csv("data/staging_billing.csv")
    df_quarantine = pd.read_csv("data/quarantine/billing_quarantine.csv")

    assert len(df_valid) + len(df_quarantine) == raw_count, "Row count mismatch between raw and valid+quarantined."
    assert (df_valid["amount_usd"] > 0).all(), "Non-positive amount leaked into staging_billing."
    assert df_valid["event_date"].notna().all(), "Null event_date leaked into staging_billing."
    assert set(df_valid["customer_id"]).issubset(set(df_crm["customer_id"])), "Orphaned customer_id in staging_billing."
    assert len(df_quarantine) > 0, "Expected malformed records to be quarantined."
    assert df_quarantine["reject_reason"].notna().all(), "Missing reject_reason in quarantine."


def test_audit_metrics_recorded():
    assert Path("data/audit_metrics.csv").exists(), "Audit metrics file missing."
    df_audit = pd.read_csv("data/audit_metrics.csv")
    assert len(df_audit) == 1
    assert df_audit.loc[0, "crm_dupes_removed"] == 15
    assert df_audit.loc[0, "billing_valid"] + df_audit.loc[0, "billing_quarantined"] == 1200
