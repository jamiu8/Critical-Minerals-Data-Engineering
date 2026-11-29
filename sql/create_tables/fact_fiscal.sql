CREATE TABLE IF NOT EXISTS analytics.fact_fiscal(
    id VARCHAR(15),
    year INT,
    ggx_ngn_bn NUMERIC(20, 2),
    ggr_ngn_bn NUMERIC(20, 2),
    record_hash TEXT,

    CONSTRAINT fk_fiscal
        FOREIGN KEY (id)
        REFERENCES analytics.dim_date(id),

    CONSTRAINT pk_fiscal
        PRIMARY KEY(id)
);
