{% macro convert_usd_b(amount, rate) %}
    ROUND(
        ({{ amount }} * 1000 / NULLIF({{ rate }}, 0)),
        2
    )
{% endmacro %}