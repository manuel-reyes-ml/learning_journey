{#
    -- let's develop a macro that
    1. queries the information schema of a database
    2. finds objects that are > 1 week old (no longer maintained)
    3. generates automated drop statements
    4. has the ability to execute those drop statements
#}

{% macro clean_stale_models(database=target.database, legacy_schemas=['analytics'], dry_run=true) %}
{#  ① Like: def clean_stale_models(database=target.database, legacy_schemas=["analytics"], dry_run=True):
       target.database = "market" (from profiles.yml). Keyword args can be overridden with --args. #}

    {% if not execute %}{{ return('') }}{% endif %}
{#  ② dbt parses every macro before running anything (execute = False at that point).
       This guard makes sure no SQL is sent during parsing. #}

    {% set managed_schemas = [] %}
    {% set keep_relations = [] %}
{#  ③ Created OUTSIDE the loop so the appends survive (see the scoping gotcha in section 2.3). #}

    {% for node in graph.nodes.values()
         if node.resource_type in ['model', 'seed', 'snapshot']
         and node.config.materialized != 'ephemeral' %}
{#  ④ Loop over every node dict, but only ones that create a real object in DuckDB. #}

        {% do managed_schemas.append(node.schema) %}
{#  ⑤ Collect WHERE dbt builds today, e.g. "staging", "marts". #}

        {% do keep_relations.append((node.schema ~ '.' ~ node.alias) | lower) %}
{#  ⑥ Collect WHAT dbt builds today, e.g. "staging.stg_prices".
       ~ joins strings; | lower makes the comparison case-insensitive. #}
    {% endfor %}

    {% for src in graph.sources.values() %}
        {% do keep_relations.append((src.schema ~ '.' ~ src.identifier) | lower) %}
    {% endfor %}
{#  ⑦ Add every declared source to the keep list, e.g. "raw.prices". It is never dropped. #}

    {% set schemas = (managed_schemas + legacy_schemas) | unique | list %}
{#  ⑧ WHERE to look = current schemas + retired ones (analytics), without duplicates.
       Result: ['marts', 'staging', 'analytics'] #}

    {{ log('Schemas scanned: ' ~ schemas | join(', '), info=true) }}

    {% set get_drop_commands_query %}
        select
            case when table_type = 'VIEW' then 'VIEW' else 'TABLE' end as drop_type,
{#  ⑨ information_schema returns 'BASE TABLE' or 'VIEW'; DROP needs 'TABLE' or 'VIEW'. #}
            'DROP ' || drop_type || ' IF EXISTS "' || table_catalog || '"."'
                || table_schema || '"."' || table_name || '";' as drop_sql
{#  ⑩ Builds the DROP statement inside SQL. || is SQL string concatenation.
       Reusing the alias drop_type in the same SELECT works in DuckDB (not in Postgres). #}
        from information_schema.tables
        where table_catalog = '{{ database }}'
{#  ⑪ No "market." prefix: information_schema is global in DuckDB (the error from earlier). #}
          and table_schema in ('{{ schemas | join("', '") }}')
{#  ⑫ Only look in the schemas from step ⑧. #}
          and lower(table_schema || '.' || table_name)
              not in ('{{ keep_relations | join("', '") }}')
{#  ⑬ THE KEY LINE: whatever exists in DuckDB but isn't expected by the code is stale. #}
        order by drop_type desc
{#  ⑭ 'VIEW' > 'TABLE' alphabetically, so views are dropped first. #}
    {% endset %}

    {% set drop_queries = run_query(get_drop_commands_query).columns['drop_sql'].values() %}
{#  ⑮ Run the SQL. run_query returns an agate Table (like a DataFrame);
       .columns['drop_sql'].values() works like df['drop_sql'].tolist(). #}

    {% if drop_queries | length == 0 %}{{ log('No stale objects found.', info=true) }}{% endif %}

    {% for query in drop_queries %}
        {% if dry_run %}
            {{ log('[dry run] ' ~ query, info=true) }}
{#  ⑯ Default: print only, change nothing. #}
        {% else %}
            {{ log('Dropping: ' ~ query, info=true) }}
            {% do run_query(query) %}
{#  ⑰ Only with --args '{dry_run: false}': actually drops the objects. #}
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
