{{ config(
    materialized = 'incremental',
    unique_key = ['id', 'inv_id'],
    incremental_strategy = 'hash_merge',
    post_hook = "{{ create_unique_index(this, ['id', 'inv_id']) }}"
) }}

SELECT
    {{ select_except(source('trade', 'fact_cap_imp'), 'record_hash')}}
FROM
    {{ source('trade', 'fact_cap_imp') }}