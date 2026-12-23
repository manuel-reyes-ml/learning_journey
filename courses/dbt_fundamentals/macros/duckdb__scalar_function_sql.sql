{#
    duckdb__scalar_function_sql
    ---------------------------
    WHAT: Writes the CREATE FUNCTION statement for every scalar SQL function
          in functions/, when the target is DuckDB.

    WHY:  dbt's default statement has a RETURNS clause, which DuckDB rejects:

            create or replace function f(x varchar)
            returns varchar as $$ ... $$ language sql;      -- fails on DuckDB

            create or replace function f(x)
            as cast((...) as varchar);                      -- works on DuckDB

    HOW dbt FINDS IT (dispatch): never call this macro yourself. During
    `dbt build`, dbt looks for scalar_function_sql with a warehouse prefix:

            DuckDB       ->  duckdb__scalar_function_sql    (this macro)
            Snowflake    ->  default__scalar_function_sql   (this macro is ignored)

          The name must match exactly, with two underscores after "duckdb".

    WHERE EACH PIECE COMES FROM ("model" = the function dbt is building now):

            target_relation.render()   ->  "dev"."dbt_mreyes"."payment_method_group"
                                           from: your profile + the function name
            model.arguments            ->  payment_method
                                           from: arguments: in _functions.yml
            model.compiled_code        ->  case ... end
                                           from: functions/payment_method_group.sql
            model.returns.data_type    ->  varchar
                                           from: returns: in _functions.yml

    NOTE: dbt does not officially support functions on DuckDB. Practice only.
#}

{% macro duckdb__scalar_function_sql(target_relation) %}

    {# 1. Full function name: database.schema.function #}
    create or replace function {{ target_relation.render() }}(

        {# 2. Argument names only, comma-separated: [a, b] -> "a, b".
              Types are left out: DuckDB 1.5 rejects typed arguments
              on a default database file. #}
        {{ model.arguments | map(attribute='name') | join(', ') }}

    {# 3. Your logic, wrapped in a cast. The cast replaces the missing
          RETURNS clause, so the output type is still guaranteed. #}
    ) as cast(({{ model.compiled_code }}) as {{ model.returns.data_type }});
    
{% endmacro %}
