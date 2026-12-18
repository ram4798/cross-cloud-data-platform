{% macro utc_date(timestamp_column) -%}
    {%- if target.type == 'bigquery' -%}
        DATE({{ timestamp_column }}, 'UTC')
    {%- else -%}
        CAST({{ timestamp_column }} AT TIME ZONE 'UTC' AS DATE)
    {%- endif -%}
{%- endmacro %}
