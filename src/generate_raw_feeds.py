from datetime import datetime, timedelta
from pathlib import Path
import json
import numpy as np
import pandas as pd

np.random.seed(606)

Path("data/raw").mkdir(parents=True, exist_ok=True)

# 1. Raw CRM Feed (CSV with intentional nulls & duplicate IDs)
crm_rows = []
base_dt = datetime(2026, 12, 1)
for i in range(1, 501):
    crm_rows.append({
        "customer_id": i,
        "region": np.random.choice(
            ["North", "South", "East", "West", None],
            p=[0.24, 0.24, 0.24, 0.24, 0.04],
        ),
        "tier": np.random.choice(["SMB", "Mid-Market", "Enterprise"], p=[0.5, 0.3, 0.2]),
        "created_at": (base_dt - timedelta(days=int(np.random.randint(1, 365)))).strftime("%Y-%m-%d"),
    })
# Inject 15 duplicate rows
df_crm = pd.DataFrame(crm_rows + crm_rows[:15])
df_crm.to_csv("data/raw/crm_customers.csv", index=False)

# 2. Raw Billing Events (JSONL with negative amounts & missing timestamps)
with open("data/raw/billing_events.jsonl", "w", encoding="utf-8") as f:
    for i in range(1, 1201):
        amt = round(float(np.random.uniform(50, 2500)), 2)
        if i % 40 == 0:
            amt = -amt  # Bad record: negative charge
        event = {
            "event_id": f"EVT-{i:05d}",
            "customer_id": int(np.random.randint(1, 515)),  # Some orphaned IDs > 500
            "amount_usd": amt,
            "event_date": (
                None
                if i % 55 == 0
                else (base_dt - timedelta(days=int(np.random.randint(0, 90)))).strftime("%Y-%m-%d")
            ),
            "status": np.random.choice(["paid", "refunded", "failed"], p=[0.85, 0.08, 0.07]),
        }
        f.write(json.dumps(event) + "\n")

print("Raw messy feeds generated in data/raw/")
