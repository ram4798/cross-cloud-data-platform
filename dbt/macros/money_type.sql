{% macro money_type(precision=14) -%}
    {%- if target.type == 'bigquery' -%}
        NUMERIC
    {%- else -%}
        DECIMAL({{ precision }}, 2)
    {%- endif -%}
{%- endmacro %}
