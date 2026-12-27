{{ config(
    materialized = 'incremental',
    unique_key = ['id', 'mineral_id'],
    incremental_strategy = 'hash_merge',
    post_hook = "{{ create_unique_index(this, ['id', 'mineral_id']) }}"
) }}

{% set selected_columns = ['record_hash', 'fob_usd', 'unit_usd_kg'] %}

SELECT
    {{ select_except(ref('fact_mineral_usd_m'), selected_columns) }}
FROM
    {{ ref('fact_mineral_usd_m') }}