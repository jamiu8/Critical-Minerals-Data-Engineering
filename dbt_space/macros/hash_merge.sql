{% macro get_incremental_hash_merge_sql(arg_dict) %}

    {% set target_relation = arg_dict['target_relation'] %}
    {% set temp_relation = arg_dict['temp_relation'] %}
    {% set unique_key = arg_dict['unique_key'] %}
    {% set dest_columns = arg_dict['dest_columns'] %}

    {% if unique_key is string %}
        {% set unique_keys = [unique_key] %}
    {% else %}
        {% set unique_keys = unique_key %}
    {% endif %}

    {% if not unique_keys %}
        {{ exceptions.raise_compiler_error(
            "hash_merge requires a unique_key."
        ) }}
    {% endif %}

    INSERT INTO {{ target_relation }} AS DBT_INTERNAL_DEST (
        {% set ns = namespace(first=true) %}

        {% for column in dest_columns %}
            {% if target_relation.schema != "mart" or column.name != "record_hash" %}
                {% if not ns.first %}, {% endif %}
                {{ adapter.quote(column.name) }}
                {% set ns.first = false %}
            {% endif %}
        {% endfor %}
    )

    SELECT
        {% set ns = namespace(first=true) %}

        {% for column in dest_columns %}
            {% if target_relation.schema != "mart" or column.name != "record_hash" %}
                {% if not ns.first %}, {% endif %}
                {{ adapter.quote(column.name) }}
                {% set ns.first = false %}
            {% endif %}
        {% endfor %}
    FROM {{ temp_relation }}

    ON CONFLICT (
        {% for key in unique_keys %}
            {{ adapter.quote(key) }}
            {% if not loop.last %}, {% endif %}
        {% endfor %}
    )

    DO UPDATE SET

        {% set ns = namespace(first=true) %}

        {% for column in dest_columns %}
            {% if column.name not in unique_keys %}
                {% if target_relation.schema != "mart" or column.name != "record_hash" %}

                    {% if not ns.first %}, {% endif %}

                    {{ adapter.quote(column.name) }} =
                        EXCLUDED.{{ adapter.quote(column.name) }}

                    {% set ns.first = false %}

                {% endif %}
            {% endif %}
        {% endfor %}

    {% if target_relation.schema == "mart" %}
        WHERE
            {% set ns = namespace(first=true) %}

            {% for column in dest_columns %}
                {% if column.name not in unique_keys and column.name != "record_hash" %}
                    {% if not ns.first %} OR {% endif %}

                    DBT_INTERNAL_DEST.{{ adapter.quote(column.name) }}
                        IS DISTINCT FROM
                        EXCLUDED.{{ adapter.quote(column.name) }}

                    {% set ns.first = false %}
                {% endif %}
            {% endfor %}

    {% else %}
        WHERE
            DBT_INTERNAL_DEST.{{ adapter.quote('record_hash') }}
            IS DISTINCT FROM
            EXCLUDED.{{ adapter.quote('record_hash') }}
    {% endif %}

{% endmacro %}