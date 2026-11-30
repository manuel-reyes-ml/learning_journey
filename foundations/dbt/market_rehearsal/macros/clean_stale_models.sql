{#
    -- let's develop a macro that
    1. queries the information schema of a database
    2. finds objects that are > 1 week old (no longer maintained)
    3. generates automated drop statements
    4. has the ability to execute those drop statements
#}

{% macro clean_stale_models(database=target.database, schema='analytics', days=7, dry_run=True) %}

    {% set prod_schemas = ['analytics', 'raw', 'staging', 'intermediate', 'marts'] %}
    {% set get_drop_commands_query %}
        select
            case
                when table_type = 'VIEW'
                    then table_type
                else
                    'TABLE'
            end as drop_type,
            'DROP ' || drop_type || ' {{ database | upper }}.' || table_schema || '.' || table_name || ';'
        from information_schema.tables
        where table_catalog = '{{ database }}'
        and table_schema in {{ prod_schemas if schema == 'analytics' }}
    {% endset %}

    {{ log('\nGenerating cleanup queries...\n', info=True) }}
    {% set drop_queries = run_query(get_drop_commands_query).columns[1].values() %}

    {% for query in drop_queries %}
        {% if dry_run %}
            {{ log(query, info=True) }}
        {% else %}
            {{ log('Dropping object with command: ' ~ query, info=True) }}
            {% do run_query(query) %}
        {% endif %}
    {% endfor %}

{% endmacro %}

-- In DuckDB, information_schema isn't inside your market database. It's a global view that lives
-- in DuckDB's built-in system catalog. So market.information_schema.tables fails, while plain
-- information_schema.tables works and lists tables from every attached database.

-- table_catalog is the name of the database containing the table, so this is how you scope
-- the results to market.
