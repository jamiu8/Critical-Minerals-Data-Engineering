CREATE TABLE IF NOT EXISTS raw.fact_nfx(
    id VARCHAR(15),
    year INT,
    rate_ngn_usd NUMERIC(20, 2),
    close NUMERIC(20, 2),
    record_hash TEXT,

    CONSTRAINT fk_fact_nfx
        FOREIGN KEY (id)
        REFERENCES raw.dim_date(id),

    CONSTRAINT pk_fact_nfx
        PRIMARY KEY(id)
);
