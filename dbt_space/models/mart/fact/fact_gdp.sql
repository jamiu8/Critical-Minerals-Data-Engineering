{{ config(
    materialized = 'incremental',
    unique_key = ["id", "sector_id"],
    incremental_strategy = 'hash_merge',
    post_hook = "{{ create_unique_index(this, ['id', 'sector_id']) }}"
) }}

{% set selected_columns = ['record_hash', 'avg_qt_rate', 'gdp_ngn_m'] %}

SELECT
    {{ select_except(ref('fact_gdp_usd_m'), selected_columns) }}
FROM
    {{ ref('fact_gdp_usd_m') }}