{% macro convert_usd_m(amount, rate) %}
    ROUND(
        ({{ amount }} / NULLIF({{ rate }}, 0)),
        2
    )
{% endmacro %}