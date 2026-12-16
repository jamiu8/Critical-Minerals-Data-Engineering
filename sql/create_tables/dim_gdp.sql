CREATE TABLE IF NOT EXISTS raw.dim_gdp(
    sector_id VARCHAR(4) PRIMARY KEY,
    sector_name TEXT NOT NULL UNIQUE
    );