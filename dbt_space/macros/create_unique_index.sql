{% macro create_unique_index(target_relation, unique_key) %}

    {% if unique_key is string %}
        {% set unique_keys = [unique_key] %}
    {% else %}
        {% set unique_keys = unique_key %}
    {% endif %}

    {% if unique_keys %}
        {% set index_name = 'idx_' ~ target_relation.identifier ~ '_unique' %}

        CREATE UNIQUE INDEX IF NOT EXISTS
            {{ adapter.quote(index_name) }}
        ON {{ target_relation }} (
            {% for key in unique_keys %}
                {{ adapter.quote(key) }}
                {% if not loop.last %}, {% endif %}
            {% endfor %}
        );

    {% endif %}

{% endmacro %}
