{{ config(
    materialized = 'incremental',
    unique_key = 'id',
    incremental_strategy = 'hash_merge',
    post_hook = "{{ create_unique_index(this, 'id') }}"
) }}

SELECT
    {{ select_except(source('trade', 'fact_cpi'), 'record_hash') }}
FROM
    {{ source('trade', 'fact_cpi') }}