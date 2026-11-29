CREATE TABLE IF NOT EXISTS analytics.fact_gdp(
    id VARCHAR(15),
    sector_id VARCHAR(4),
    gdp_ngn_m NUMERIC(20, 2),
    gdp_growth_pct DOUBLE PRECISION,
    record_hash TEXT,

    CONSTRAINT fk_gdp_date
        FOREIGN KEY (id)
        REFERENCES analytics.dim_date(id),
    
    CONSTRAINT fk_gdp_sector
        FOREIGN KEY (sector_id)
        REFERENCES analytics.dim_gdp(sector_id),

    CONSTRAINT pk_gdp
        PRIMARY KEY (id, sector_id)
);