{{ config(
    materialized = 'incremental',
    unique_key = ['id', 'mineral_id'],
    incremental_strategy = 'hash_merge',
    post_hook = "{{ create_unique_index(this, ['id', 'mineral_id']) }}"
) }}

WITH date_dim AS (
    SELECT
        d.*,
        m.mineral_id,
        m.net_weight_kg,
        m.fob_usd_m
    FROM
        {{ ref('dim_date') }} d
    JOIN
        {{ ref('fact_mineral') }} m
    ON 
        d.id = m.id
),

pivot_ci AS (
    SELECT
        id, 
        SUM(cap_imp_usd_m) FILTER(WHERE inv_id = '001') AS FDI_usd_m
    FROM
        {{ ref('fact_cap_imp') }}
    GROUP BY id
),

merge_date AS (
SELECT
    d.id,
    d.year,
    d.quarters,
    ci.FDI_usd_m
FROM
    pivot_ci ci
JOIN {{ ref('dim_date')}} d
ON ci.id = d.id
)


SELECT
    j.id,
    j.mineral_id,
    j.net_weight_kg,
    j.fob_usd_m AS minerals_export_usd_m,
    t.exports_fob_usd_m AS total_exports_usd_m,
    t.non_crude_oil_exports_usd_m,
    c.headline_inflation_pct,
    ci.FDI_usd_m
FROM
    date_dim j
LEFT JOIN {{ ref('fact_trade') }} t
ON j.id = t.id
LEFT JOIN {{ ref('fact_cpi') }} c
ON j.id = c.id
LEFT JOIN merge_date ci
ON j.year = ci.year AND j.quarters = ci.quarters
