{{ config(
    materialized = 'incremental',
    unique_key = ['id', 'mineral_id'],
    incremental_strategy = 'hash_merge',
    post_hook = "{{ create_unique_index(this, ['id', 'mineral_id']) }}"
) }}

SELECT 
    id,
    mineral_id,
    net_weight_kg,
    fob_usd,
    {{ convert_usd('fob_usd') }} AS fob_usd_m,
    unit_usd_kg,
    ({{ convert_usd('fob_usd') }} * 1000000)
        / NULLIF(net_weight_kg, 0) AS unit_usd_kg_m,
    record_hash 
FROM
    {{ source('mineral', 'fact_mineral') }}