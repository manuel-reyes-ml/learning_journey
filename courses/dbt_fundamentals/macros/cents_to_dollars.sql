{%- macro cents_to_dollars(column_name, decimal_places=2) -%}
    cast(round(({{ column_name }}) / 100, {{ decimal_places }}) as decimal(18, {{ decimal_places }}))
{%- endmacro %}
