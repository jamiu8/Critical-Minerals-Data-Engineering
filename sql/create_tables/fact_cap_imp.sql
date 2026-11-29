CREATE TABLE IF NOT EXISTS analytics.fact_cap_imp(
    id VARCHAR(15),
    inv_id VARCHAR(4),
    cap_imp_usd_m NUMERIC(20, 2),
    record_hash TEXT,
    
    CONSTRAINT fk_cap_imp_date
        FOREIGN KEY (id)
        REFERENCES analytics.dim_date(id),
    
    CONSTRAINT fk_cap_imp
        FOREIGN KEY (inv_id)
        REFERENCES analytics.dim_cap_imp(inv_id),

    CONSTRAINT pk_cap_imp
        PRIMARY KEY (id, inv_id)
    );