CREATE TABLE IF NOT EXISTS raw.fact_fiscal(
    id VARCHAR(15),
    year INT,
    ggx_ngn_bn NUMERIC(20, 2),
    ggr_ngn_bn NUMERIC(20, 2),
    record_hash TEXT,

    CONSTRAINT fk_fiscal
        FOREIGN KEY (id)
        REFERENCES raw.dim_date(id),

    CONSTRAINT pk_fiscal
        PRIMARY KEY(id)
);
