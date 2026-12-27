
{% macro select_except(relation, exclude=[]) %}

    {% if exclude is string %}
        {% set exclude = [exclude] %}
    {% endif %}

    {% set columns = adapter.get_columns_in_relation(relation) %}

    {% set selected_columns = [] %}

    {% for column in columns %}
        {% if column.name | lower not in exclude | map('lower') | list %}
            {% do selected_columns.append(adapter.quote(column.name)) %}
        {% endif %}
    {% endfor %}

    {{ selected_columns | join(', ') }}

{% endmacro %}
