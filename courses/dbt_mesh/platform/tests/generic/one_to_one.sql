{% test one_to_one(model, column_name, paired_column) %}

    with pairs as (
        -- repeated combinations collapse to one row
        select distinct
            {{ column_name }} as value_a,
            {{ paired_column }} as value_b
        from {{ model }}
        where {{ column_name }} is not null
            and {{ paired_column }} is not null
    )

    -- same ID with more than one name
    select
        '{{ column_name }}' as conflicting_column,
        cast(value_a as {{ dbt.type_string() }}) as conflicting_value,
        count(*) as distinct_matches
    from pairs
    group by value_a
    having count(*) > 1

    union all

    -- same name with more than one ID
    select
        '{{ paired_column }}',
        cast(value_b as {{ dbt.type_string() }}),
        count(*),
    from pairs
    group by value_b
    having count(*) > 1

{% endtest %}
