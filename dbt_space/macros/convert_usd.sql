{% macro convert_usd(amount) %}
       ROUND(({{ amount }} / 1000000), 5)
    
{% endmacro %}