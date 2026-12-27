{{ config(
    materialized = 'incremental',
    unique_key = 'id',
    incremental_strategy = 'hash_merge',
    post_hook = "{{ create_unique_index(this, 'id') }}"
) }}

{% set selected_columns = ['record_hash', 'avg_rate', 'ggx_ngn_bn', 'ggr_ngn_bn'] %}

SELECT 
    {{ select_except(ref('fact_fiscal_usd_m'), selected_columns) }}
FROM
    {{ ref('fact_fiscal_usd_m') }}