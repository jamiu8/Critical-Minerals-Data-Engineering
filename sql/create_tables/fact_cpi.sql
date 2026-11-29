CREATE TABLE IF NOT EXISTS analytics.fact_cpi(
    id VARCHAR(15),
    headline_inflation_pct DOUBLE PRECISION,
    food_inflation_pct DOUBLE PRECISION,
    core_inflation_pct DOUBLE PRECISION,
    source TEXT NOT NULL,
    record_hash TEXT NOT NULL,
    
    CONSTRAINT fk_cpi
        FOREIGN KEY (id)
        REFERENCES analytics.dim_date(id),

    CONSTRAINT pk_cpi
        PRIMARY KEY(id)
    );
