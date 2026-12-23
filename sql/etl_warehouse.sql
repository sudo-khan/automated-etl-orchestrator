-- ============================================================================
-- PostgreSQL Staging-to-Mart Warehouse DDL & Idempotent Upsert Pipeline
-- ============================================================================

CREATE TABLE IF NOT EXISTS stg_customers (
    customer_id INT PRIMARY KEY,
    region VARCHAR(40) NOT NULL,
    tier VARCHAR(40) NOT NULL,
    created_at DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS stg_billing (
    event_id VARCHAR(30) PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES stg_customers(customer_id),
    amount_usd NUMERIC(12,2) NOT NULL CHECK (amount_usd > 0),
    event_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS pipeline_run_audit (
    batch_id VARCHAR(40) PRIMARY KEY,
    crm_raw INT NOT NULL,
    crm_dupes_removed INT NOT NULL,
    billing_valid INT NOT NULL,
    billing_quarantined INT NOT NULL,
    latency_ms NUMERIC(10,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS mart_customer_revenue (
    customer_id INT PRIMARY KEY REFERENCES stg_customers(customer_id),
    region VARCHAR(40) NOT NULL,
    tier VARCHAR(40) NOT NULL,
    paid_orders INT NOT NULL,
    total_paid_usd NUMERIC(12,2) NOT NULL,
    last_event_date DATE
);

CREATE INDEX IF NOT EXISTS idx_stg_billing_customer ON stg_billing(customer_id);
CREATE INDEX IF NOT EXISTS idx_stg_billing_status ON stg_billing(status);

-- ============================================================================
-- Staging Load Example (run via psql from repository root)
-- ============================================================================
-- \copy stg_customers FROM 'data/staging_customers.csv' CSV HEADER;
-- \copy stg_billing FROM 'data/staging_billing.csv' CSV HEADER;
-- \copy pipeline_run_audit FROM 'data/audit_metrics.csv' CSV HEADER;

-- ============================================================================
-- Idempotent Mart Upsert: mart_customer_revenue
-- Safe to re-run on every batch without creating duplicate customer rows.
-- ============================================================================
INSERT INTO mart_customer_revenue (
    customer_id,
    region,
    tier,
    paid_orders,
    total_paid_usd,
    last_event_date
)
SELECT
    c.customer_id,
    c.region,
    c.tier,
    COUNT(b.event_id) FILTER (WHERE b.status = 'paid') AS paid_orders,
    COALESCE(SUM(b.amount_usd) FILTER (WHERE b.status = 'paid'), 0.00) AS total_paid_usd,
    MAX(b.event_date) AS last_event_date
FROM stg_customers c
LEFT JOIN stg_billing b
    ON c.customer_id = b.customer_id
GROUP BY c.customer_id, c.region, c.tier
ON CONFLICT (customer_id) DO UPDATE SET
    region = EXCLUDED.region,
    tier = EXCLUDED.tier,
    paid_orders = EXCLUDED.paid_orders,
    total_paid_usd = EXCLUDED.total_paid_usd,
    last_event_date = EXCLUDED.last_event_date;
