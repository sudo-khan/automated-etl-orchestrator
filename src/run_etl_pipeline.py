from datetime import datetime, timezone
from pathlib import Path
import json
import logging
import time
import pandas as pd


def configure_logging(log_path: Path = Path("logs/etl_run.log")) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(log_path),
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )


def run_pipeline() -> pd.DataFrame:
    Path("data/quarantine").mkdir(parents=True, exist_ok=True)
    configure_logging()

    t0 = time.time()
    batch_id = datetime.now(timezone.utc).strftime("BATCH_%Y%m%d_%H%M%S")
    logging.info("Starting %s", batch_id)

    # --- Extract & Clean CRM ---
    df_crm = pd.read_csv("data/raw/crm_customers.csv")
    raw_crm_cnt = len(df_crm)
    df_crm["region"] = df_crm["region"].fillna("Unknown")
    df_crm_clean = df_crm.drop_duplicates(subset=["customer_id"], keep="last").copy()
    crm_dupes = raw_crm_cnt - len(df_crm_clean)
    df_crm_clean.to_csv("data/staging_customers.csv", index=False)

    # --- Extract, Validate & Quarantine Billing ---
    with open("data/raw/billing_events.jsonl", encoding="utf-8") as f:
        billing_rows = [json.loads(line) for line in f]
    df_bill = pd.DataFrame(billing_rows)
    valid_cust_ids = set(df_crm_clean["customer_id"])

    is_valid_amt = df_bill["amount_usd"] > 0
    is_valid_dt = df_bill["event_date"].notna()
    is_valid_fk = df_bill["customer_id"].isin(valid_cust_ids)

    valid_mask = is_valid_amt & is_valid_dt & is_valid_fk
    df_valid = df_bill[valid_mask].copy()
    df_quarantine = df_bill[~valid_mask].copy()
    df_quarantine["reject_reason"] = (
        (~is_valid_amt[~valid_mask]).map({True: "non_positive_amount;", False: ""})
        + (~is_valid_dt[~valid_mask]).map({True: "null_event_date;", False: ""})
        + (~is_valid_fk[~valid_mask]).map({True: "orphaned_customer_id;", False: ""})
    )

    df_valid.to_csv("data/staging_billing.csv", index=False)
    df_quarantine.to_csv("data/quarantine/billing_quarantine.csv", index=False)

    elapsed_ms = round((time.time() - t0) * 1000, 2)
    audit = pd.DataFrame([{
        "batch_id": batch_id,
        "crm_raw": raw_crm_cnt,
        "crm_dupes_removed": crm_dupes,
        "billing_valid": len(df_valid),
        "billing_quarantined": len(df_quarantine),
        "latency_ms": elapsed_ms,
    }])
    audit.to_csv("data/audit_metrics.csv", index=False)
    logging.info(
        "Completed %s in %sms | Valid=%d | Quarantined=%d",
        batch_id,
        elapsed_ms,
        len(df_valid),
        len(df_quarantine),
    )
    print(audit.to_string(index=False))
    return audit


if __name__ == "__main__":
    run_pipeline()
