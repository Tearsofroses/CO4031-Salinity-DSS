{# Use the folder's schema (staging, dw, marts) as is, instead of dbt's default "dw_staging". #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name if custom_schema_name is not none else target.schema }}
{%- endmacro %}
