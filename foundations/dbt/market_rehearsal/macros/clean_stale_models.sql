{#
    -- let's develop a macro that
    1. queries the information schema of a database
    2. finds objects that are > 1 week old (no longer maintained)
    3. generates automated drop statements
    4. has the ability to execute those drop statements
#}

{% macro clean_stale_models(database=target.database, legacy_schemas=['analytics', 'dbt_mreyes'], dry_run=true) %}
    {#- dbt parses first; only run queries at execution time -#}
    {% if not execute %}{{ return('') }}{% endif %}.

    {#- 1. Schemas + relations dbt manages NOW (already resolved by generate_schema_name) -#}
    {% set managed_schemas = [] %}
    {% set keep_relations = [] %}
    {% for node in graph.nodes.values()
        if node.resource_type in ['model', 'seed', 'snapshot']
        and node.config.materialized != 'ephemeral' %}{#- ephemeral = never built in the DB -#}
        {% do managed_schemas.append(node.schema) %}
        {% do keep_relations.append((node.schema ~ '.' ~ node.alias) | lower) %}
    {% endfor %}

    {#- 2. Never drop declared sources (raw data loaded outside dbt) -#}
    {% for src in graph.sources.values() %}
        {% do keep_relations.append((src.schema ~ '.' ~ src.identifier) | lower) %}
    {% endfor %}

    {% set schemas = (managed_schemas + legacy_schemas) | unique | list %}
    {{ log('Schemas scanned: ' ~ schemas | join(', '), info=true) }}

    {% set get_drop_commands_query %}
    {#- ACTUAL vs EXPECTED: let DuckDB find what exists but isn't expected -#}
        select
            case when table_type = 'VIEW' then 'VIEW' else 'TABLE' end as drop_type,
            'DROP ' || drop_type || ' IF EXISTS "' || table_catalog || '"."'
            || table_schema || '"."' || table_name || '";' as drop_sql
        from information_schema.tables
        where table_catalog = '{{ database }}'
        and table_schema in ('{{ schemas | join("', '") }}')
        and lower(table_schema || '.' || table_name)
            not in ('{{ keep_relations | join("', '") }}')
        order by drop_type desc  -- views first, then tables
    {% endset %}

    {{ log('\nGenerating cleanup queries...\n', info=true) }}
    {% set drop_queries = run_query(get_drop_commands_query).columns['drop_sql'].values() %}
    {% if drop_queries | length == 0 %}{{ log('No stale objects found.', info=true) }}{% endif %}
    {% for query in drop_queries %}
        {% if dry_run %}
            {{ log('[dry run] ' ~ query, info=true) }}
        {% else %}
            {{ log('Dropping: ' ~ query, info=true) }}
            {% do run_query(query) %}
        {% endif %}
    {% endfor %}

{% endmacro %}

-- In DuckDB, information_schema isn't inside your market database. It's a global view that lives
-- in DuckDB's built-in system catalog. So market.information_schema.tables fails, while plain
-- information_schema.tables works and lists tables from every attached database.

-- table_catalog is the name of the database containing the table, so this is how you scope
-- the results to market.

-- In dbt, the execute variable is a boolean context variable (True or False) that indicates
-- whether dbt is currently running in execution mode rather than parse mode.
-- It prevents database queries inside Jinja (like run_query or dbt_utils.get_column_values)
-- from firing while dbt is just parsing your project to build the dependency graph (DAG).

-- Every time you run a dbt command (like dbt run, dbt build, or dbt compile), dbt goes
-- through two distinct stages:
--  1. Parse Phase (execute == False): dbt reads all your SQL and YAML files, renders the
--    Jinja, and maps out ref() and source() calls to build the DAG. No queries are supposed
--    to hit your data warehouse yet.
--  2. Execute Phase (execute == True): dbt actually runs the compiled SQL against your warehouse
--     in the order determined by the DAG.
