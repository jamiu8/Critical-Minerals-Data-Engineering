{{ config(
    materialized = 'incremental',
    unique_key = 'id',
    incremental_strategy = 'hash_merge',
    post_hook = "{{ create_unique_index(this, 'id') }}"
) }}

WITH latest_nfx AS (

    SELECT
        year,
        ROUND(AVG(rate_ngn_usd), 2) as avg_rate
    FROM {{ source('trade', 'fact_nfx') }}
    GROUP BY year
    ORDER BY year

)

SELECT 
    f.id,
    f.year,
    f.ggx_ngn_bn,
    f.ggr_ngn_bn,
    nf.avg_rate,
    {{ convert_usd_b('f.ggr_ngn_bn', 'nf.avg_rate') }} AS ggr_usd_m,
    {{ convert_usd_b('f.ggx_ngn_bn', 'nf.avg_rate') }} AS ggx_usd_m,
    f.record_hash
FROM {{ source('revenue', 'fact_fiscal') }} AS f
LEFT JOIN latest_nfx AS nf
    ON f.year = nf.year