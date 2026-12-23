{{ config(
    materialized = 'incremental',
    unique_key = ["id", "sector_id"],
    incremental_strategy = 'hash_merge',
    post_hook = "{{ create_unique_index(this, ['id', 'sector_id']) }}"
) }}

WITH qt_avg_rate AS (
    SELECT 
        d.year, 
        d.quarters,
        ROUND(AVG(fd.rate_ngn_usd), 2) AS avg_qt_rate
    FROM 
        {{ source('dates', 'dim_date') }} d
    LEFT JOIN
         {{ ref("full_date_nfx") }} fd
    ON 
        d.id = fd.id
    GROUP BY
        d.year, d.quarters
),

gdp_rate AS (
    SELECT
        g.id,
        g.sector_id,
        g.gdp_ngn_m,
        d.full_date,
        d.year,
        d.quarters,
        ar.avg_qt_rate,
        {{ convert_usd_m('g.gdp_ngn_m', 'ar.avg_qt_rate') }} AS gdp_usd_m
    FROM
        {{ source('revenue', 'fact_gdp') }} g
    JOIN {{ source('dates', 'dim_date') }} d 
    ON g.id = d.id
    JOIN qt_avg_rate ar 
    ON d.year = ar.year AND d.quarters = ar.quarters
    ORDER BY d.full_date
)

SELECT
    g.id,
    g.sector_id,
    g.gdp_ngn_m,
    gr.avg_qt_rate,
    gr.gdp_usd_m,
    g.gdp_growth_pct, 
    g.record_hash
FROM
    gdp_rate gr
JOIN {{ source('revenue', 'fact_gdp') }} g
ON gr.id = g.id and gr.sector_id = g.sector_id
