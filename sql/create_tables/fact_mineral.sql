CREATE TABLE IF NOT EXISTS analytics.fact_mineral(
    id VARCHAR(15),
    mineral_id INT,
    net_weight_kg DOUBLE PRECISION,
    fob_usd NUMERIC(20, 2),
    source TEXT NOT NULL,
    unit_usd_kg NUMERIC(20, 6),
    record_hash TEXT,

    CONSTRAINT fk_mineral_date
        FOREIGN KEY (id)
        REFERENCES analytics.dim_date(id),
        
    CONSTRAINT fk_mineral
        FOREIGN KEY (mineral_id)
        REFERENCES analytics.dim_mineral(mineral_id),
        
    CONSTRAINT pk_fact_mineral
        PRIMARY KEY (id, mineral_id)
    );