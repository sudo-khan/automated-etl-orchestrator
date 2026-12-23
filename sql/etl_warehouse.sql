DROP TABLE IF EXISTS mart_customer_revenue CASCADE;
DROP TABLE IF EXISTS stg_billing CASCADE;
DROP TABLE IF EXISTS stg_customers CASCADE;
DROP TABLE IF EXISTS pipeline_run_audit CASCADE;

CREATE TABLE stg_customers (
    customer_id INT PRIMARY KEY,
    region VARCHAR(40) NOT NULL,
    tier VARCHAR(40) NOT NULL,
    created_at DATE NOT NULL
);

CREATE TABLE stg_billing (
    event_id VARCHAR(30) PRIMARY KEY,
    customer_id INT REFERENCES stg_customers(customer_id),
    amount_usd NUMERIC(12,2) NOT NULL,
    event_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL
);

CREATE TABLE pipeline_run_audit (
    batch_id VARCHAR(40) PRIMARY KEY,
    crm_raw INT NOT NULL,
    crm_dupes_removed INT NOT NULL,
    billing_valid INT NOT NULL,
    billing_quarantined INT NOT NULL,
    latency_ms NUMERIC(10,2) NOT NULL
);

CREATE TABLE mart_customer_revenue (
    customer_id INT PRIMARY KEY,
    region VARCHAR(40) NOT NULL,
    tier VARCHAR(40) NOT NULL,
    paid_orders INT NOT NULL,
    total_paid_usd NUMERIC(12,2) NOT NULL,
    last_event_date DATE
);
