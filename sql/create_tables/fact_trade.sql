CREATE TABLE IF NOT EXISTS analytics.fact_trade(
    id VARCHAR(15),
    imports_ngn_m NUMERIC(20, 2),
    exports_fob_ngn_m NUMERIC (20, 2),
    trade_balance_ngn_m NUMERIC (20, 2),
    crude_oil_exports_ngn_m NUMERIC (20, 2),
    non_crude_oil_exports_ngn_m NUMERIC (20, 2),
    record_hash TEXT,

    CONSTRAINT fk_fact_trade
        FOREIGN KEY (id)
        REFERENCES analytics.dim_date(id),

    CONSTRAINT pk_fact_trade
        PRIMARY KEY(id)
);