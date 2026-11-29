CREATE TABLE IF NOT EXISTS analytics.fact_nfx(
    id VARCHAR(15),
    rate_ngn_usd DOUBLE PRECISION,
    close DOUBLE PRECISION,
    record_hash TEXT,

    CONSTRAINT fk_fact_nfx
        FOREIGN KEY (id)
        REFERENCES analytics.dim_date(id),

    CONSTRAINT pk_fact_nfx
        PRIMARY KEY(id)
);
