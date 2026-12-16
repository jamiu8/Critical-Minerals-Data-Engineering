CREATE TABLE IF NOT EXISTS raw.dim_cap_imp(
    inv_id VARCHAR(4) PRIMARY KEY,
    inv_type TEXT NOT NULL UNIQUE
    );