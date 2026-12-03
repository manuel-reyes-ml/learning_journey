"""Types for the `dbt` object that dbt passes to a Snowflake Python model.

For the type checker only: models import this under `if TYPE_CHECKING:`, so it never
runs and never ships to Snowflake. It mirrors the `dbtObj` class dbt adds to every
compiled Python model (dbt-core: include/global_project/macros/python_model/python.sql).
Lives in `typings/` at the VS Code workspace root, Pylance's default stub path.
"""

from typing import Any, Protocol

from snowflake.snowpark import DataFrame

# small Protocol classes that only the type checker reads.
# A Protocol is the shell: it lists the names, arguments and return types
# an object must have, and the ... stands in for a body you never write.
# The type checker only reads those signatures; it never calls them.
#
# dbt's real dbtObj (the class dbt generates for every compiled Python model)
# never inherits from our DbtObj. It doesn't need to: Python's type system has
# two ways to decide whether types match, and structural subtyping is the static,
# checked version of duck typing. If an object has the same members with compatible
# types, the checker accepts it. Under this design an object qualifies by what it has,
# regardless of the class it was built from at run time.


class DbtConfig(Protocol):
    """`dbt.config`: call it to set configs, read them back with get / meta_get."""

    def __call__(self, **kwargs: Any) -> None: ...

    def get(self, key: str, default: Any = None) -> Any: ...

    def meta_get(self, key: str, default: Any = None) -> Any: ...


class DbtThis(Protocol):
    """`dbt.this`: where this model's own table lives."""

    database: str
    schema: str
    identifier: str


class DbtObj(Protocol):
    """The `dbt` argument of `def model(dbt, session)` on Snowflake."""

    config: DbtConfig
    this: DbtThis
    is_incremental: bool

    def ref(self, *args: str, **kwargs: Any) -> DataFrame: ...

    def source(self, source_name: str, table_name: str) -> DataFrame: ...
