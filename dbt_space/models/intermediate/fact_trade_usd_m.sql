{{ config(
    materialized = 'incremental',
    unique_key = "id",
    incremental_strategy = 'hash_merge',
    post_hook = "{{ create_unique_index(this, ['id']) }}"
) }}

WITH qt_avg_rate AS (
    SELECT 
        d.year, 
        d.month,
        ROUND(AVG(fd.rate_ngn_usd), 2) AS avg_qt_rate
    FROM 
        {{ source('dates', 'dim_date') }} d
    LEFT JOIN
         {{ ref("full_date_nfx") }} fd
    ON 
        d.id = fd.id
    GROUP BY
        d.year, d.month
),

trade_rate AS (
    SELECT
        t.id,
        t.imports_ngn_m,
        t.exports_fob_ngn_m,
        t.trade_balance_ngn_m,
        t.crude_oil_exports_ngn_m,
        t.non_crude_oil_exports_ngn_m,
        d.full_date,
        d.year,
        d.month,
        ar.avg_qt_rate,
        {{ convert_usd_m('imports_ngn_m', 'ar.avg_qt_rate') }} AS imports_usd_m,
        {{ convert_usd_m('exports_fob_ngn_m', 'ar.avg_qt_rate') }} AS exports_fob_usd_m,
        {{ convert_usd_m('trade_balance_ngn_m', 'ar.avg_qt_rate') }} AS trade_balance_usd_m,
        {{ convert_usd_m('crude_oil_exports_ngn_m', 'ar.avg_qt_rate') }} AS crude_oil_exports_usd_m,
        {{ convert_usd_m('non_crude_oil_exports_ngn_m', 'ar.avg_qt_rate') }} AS non_crude_oil_exports_usd_m
    FROM
        {{ source('trade', 'fact_trade') }} t
    JOIN {{ source('dates', 'dim_date') }} d 
    ON t.id = d.id
    JOIN qt_avg_rate ar 
    ON d.year = ar.year AND d.month = ar.month
    ORDER BY d.full_date
)

SELECT
    t.id,
    tr.avg_qt_rate,
    t.imports_ngn_m,
    tr.imports_usd_m,
    t.exports_fob_ngn_m,
    tr.exports_fob_usd_m,
    t.trade_balance_ngn_m,
    tr.trade_balance_usd_m,
    t.crude_oil_exports_ngn_m,
    tr.crude_oil_exports_usd_m,
    t.non_crude_oil_exports_ngn_m,
    tr.non_crude_oil_exports_usd_m,
    t.record_hash
FROM
    trade_rate tr
JOIN
    {{ source('trade', 'fact_trade')}} t
ON
    tr.id = t.id
