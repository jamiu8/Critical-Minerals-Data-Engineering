{{ config(
    materialized = 'incremental',
    unique_key = ['id', 'mineral_id'],
    incremental_strategy = 'hash_merge',
    post_hook = "{{ create_unique_index(this, ['id', 'mineral_id']) }}"
) }}

WITH pivot_gdp1 AS(
    SELECT
        id,
        SUM(gdp_usd_m) FILTER (WHERE sector_id = '001') AS metal_ores_gdp,
        SUM(gdp_usd_m) FILTER (WHERE sector_id = '004') AS quarry_gdp,
        SUM(gdp_usd_m) FILTER (WHERE sector_id = '006') AS trade_gdp
    FROM
        {{ ref('fact_gdp')}} g
    GROUP BY id
),

pivot_gdp AS (
        SELECT
        g.id,
        d.year,
        d.quarters,
        g.metal_ores_gdp,
        g.quarry_gdp,
        g.trade_gdp
    FROM
        pivot_gdp1 g
    JOIN {{ ref('dim_date')}} d
    ON g.id = d.id
),

date_dimension AS(
    SELECT 
        d.*,
        m.mineral_id,
        m.net_weight_kg,
        m.fob_usd_m
    FROM
        {{ ref('dim_date')}} d
    JOIN 
        {{ ref('fact_mineral')}} m
    ON d.id = m.id
),

joined_table AS(
    SELECT
        d.id,
        d.year,
        d.quarters,
        d.mineral_id,
        d.net_weight_kg,
        d.fob_usd_m,
        p.metal_ores_gdp,
        p.quarry_gdp,
        p.trade_gdp
    FROM
        date_dimension d
    JOIN pivot_gdp p
    ON d.year = p.year AND d.quarters = p.quarters
    ORDER BY d.year, d.quarters
)

SELECT
    id,
    mineral_id,
    net_weight_kg,
    fob_usd_m,
    metal_ores_gdp,
    quarry_gdp,
    trade_gdp
FROM joined_table