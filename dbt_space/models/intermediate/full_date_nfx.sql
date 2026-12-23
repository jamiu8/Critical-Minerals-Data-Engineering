{{ config(materialized = 'view') }}

WITH joined_data AS (

    SELECT
        d.*,
        nf.rate_ngn_usd

    FROM {{ source('dates', 'dim_date') }} AS d

    LEFT JOIN {{ source('trade', 'fact_nfx') }} AS nf
        ON d.id = nf.id

),

rate_groups AS (

    SELECT
        *,
        COUNT(rate_ngn_usd) OVER (
            ORDER BY full_date
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS rate_group

    FROM joined_data

),

filled_rates AS (

    SELECT
        rg.*,
        COALESCE(
        MAX(rg.rate_ngn_usd) OVER (
            PARTITION BY rate_group
        ),
        (
            SELECT nf.rate_ngn_usd
            FROM joined_data nf
            WHERE nf.full_date >= rg.full_date
              AND nf.rate_ngn_usd IS NOT NULL
            ORDER BY nf.full_date
            LIMIT 1
        )
    ) AS filled_rate

    FROM rate_groups rg

)

SELECT
    id,
    full_date,
    filled_rate AS rate_ngn_usd
FROM filled_rates