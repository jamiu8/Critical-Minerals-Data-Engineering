{{ config(
    materialized = 'incremental',
    unique_key = "id",
    incremental_strategy = 'hash_merge',
    post_hook = "{{ create_unique_index(this, ['id']) }}"
) }}

{% set selected_columns = [
    'record_hash',
    'imports_ngn_m',
    'exports_fob_ngn_m',
    'trade_balance_ngn_m',
    't.crude_oil_exports_ngn_m',
    't.non_crude_oil_exports_ngn_m',
    'avg_qt_rate'
] %}

SELECT
    {{ select_except(ref('fact_trade_usd_m'), selected_columns) }}
FROM
    {{ ref('fact_trade_usd_m') }}