-----------------------------------------------------------------
-- COMPARE ALL COLUMNS - PASSED
-----------------------------------------------------------------

{% set old_relation = adapter.get_relation(
      database = target.database,
      schema = "dbt_mreyes",
      identifier = "customer_orders_legacy"
) -%}

{% set dbt_relation = ref('fct_customer_orders') %}

{{ audit_helper.compare_all_columns(
    a_relation = old_relation,
    b_relation = dbt_relation,
    primary_key = "order_id"
) }}


-----------------------------------------------------------------
-- COMPARE ROW COUNTS - PASSED
-----------------------------------------------------------------

{% set old_relation = adapter.get_relation(
      database = target.database,
      schema = "dbt_mreyes",
      identifier = "customer_orders_legacy"
) -%}

{% set dbt_relation = ref('fct_customer_orders') %}

{{ audit_helper.compare_row_counts(
    a_relation = old_relation,
    b_relation = dbt_relation
) }}

-----------------------------------------------------------------
-- COMPARE RELATION COLUMNS - PASSED
-----------------------------------------------------------------

{% set old_relation = adapter.get_relation(
      database = target.database,
      schema = "dbt_mreyes",
      identifier = "customer_orders_legacy"
) -%}

{% set dbt_relation = ref('fct_customer_orders') %}

{{ audit_helper.compare_relation_columns(
    a_relation=old_relation,
    b_relation=dbt_relation
) }}
