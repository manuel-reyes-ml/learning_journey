"""Single source of truth for filesystem locations. Import, never recompute."""

from __future__ import annotations

import os
from functools import cache
from pathlib import Path
from typing import Final

__all__ = [
    "DATA_DIR",
    "DATA_MARKET_DIR",
    "DBT_DIR",
    "DBT_FUND_DIR",
    "DBT_MESH_DIR",
    "FOUNDATIONS_DIR",
    "FUND_DB",
    "MARKET_DB",
    "MARKET_DBT_DIR",
    "MARKET_SEEDS_DIR",
    "MESH_DB",
    "OUTPUT_DIR",
    "PROJECT_ROOT",
    "RAW_DATA_FUND_DIR",
    "RAW_DATA_MESH_DIR",
    "SQL_DIR",
    "display_path",
]

# uv.lock lives only at the workspace root (members share it), and it is
# copied into Docker images, unlike .git. Keep .git as the fallback marker.
_ROOT_MARKERS: Final[tuple[str, ...]] = ("uv.lock", ".git")


# Let the writable folders be overridden by environment variables.
#   - Local development keeps today's defaults,
#   - and the docker container points them elsewhere.
def _env_dir(var: str, default: Path) -> Path:
    """Writable dir: env-var override (containers), else the repo default (local dev)."""
    return Path(value).resolve() if (value := os.environ.get(var)) else default


# @cache = @lru_cache(maxsize=None)
# Both come from functools and do memoization: the first call with some arguments runs the
# function and stores the result, keyed by those arguments. Later calls with the same
# arguments return the stored result without running the function again.
#
# Prefer @cache on Python ≥ 3.9, and use lru_cache(maxsize=N) when arguments vary and
# memory must be bounded.
@cache
def project_root() -> Path:
    """Repo root: LJ_PROJECT_ROOT env var, else first parent containing a marker."""
    # The 'walrus' operator := assigns a value and gives that value back in the same expression.
    # A normal = is a statement, so it can't sit inside an if or a while.
    # Our code below is the same as:
    #   override = os.environ.get("LJ_PROJECT_ROOT")   # str, or None if not set
    #   if override:                                   # None and "" are both falsy
    #       return Path(override).resolve()
    if override := os.environ.get("LJ_PROJECT_ROOT"):
        return Path(override).resolve()
    for parent in Path(__file__).resolve().parents:
        if any((parent / marker).exists() for marker in _ROOT_MARKERS):
            return parent
    raise RuntimeError(
        f"No project root marker {_ROOT_MARKERS} found above {__file__}; set LJ_PROJECT_ROOT."
    )


# This is the same “define paths once in a module, import everywhere” pattern
PROJECT_ROOT: Final[Path] = project_root()

# Foundations package
FOUNDATIONS_DIR: Final[Path] = PROJECT_ROOT / "foundations"
SQL_DIR: Final[Path] = FOUNDATIONS_DIR / "sql"
DATA_DIR: Final[Path] = _env_dir("LJ_DATA_DIR", FOUNDATIONS_DIR / "data")
OUTPUT_DIR: Final[Path] = _env_dir("LJ_OUTPUT_DIR", FOUNDATIONS_DIR / "outputs")

# Market Rehearsal dbt project
DBT_DIR: Final[Path] = FOUNDATIONS_DIR / "dbt"
MARKET_DBT_DIR: Final[Path] = DBT_DIR / "market_rehearsal"
MARKET_SEEDS_DIR: Final[Path] = MARKET_DBT_DIR / "seeds"
DATA_MARKET_DIR: Final[Path] = _env_dir("LJ_DATA_MARKET_DIR", DATA_DIR / "market_seed")
MARKET_DB: Final[Path] = _env_dir("LJ_MARKET_DB", MARKET_DBT_DIR / "market.duckdb")

# dbt Fundamentals dbt project
DBT_FUND_DIR: Final[Path] = PROJECT_ROOT / "courses" / "dbt_fundamentals"
RAW_DATA_FUND_DIR: Final[Path] = DBT_FUND_DIR / "data" / "raw"
FUND_DB: Final[Path] = DBT_FUND_DIR / "data" / "raw.duckdb"

# dbt Mesh dbt project
DBT_MESH_DIR: Final[Path] = PROJECT_ROOT / "courses" / "dbt_mesh"
RAW_DATA_MESH_DIR: Final[Path] = DBT_MESH_DIR / "data" / "raw"
MESH_DB: Final[Path] = DBT_MESH_DIR / "data" / "raw.duckdb"


def display_path(path: Path) -> Path:
    """Confirm is file path is relative to Root, if not give same Path"""
    shown = path.relative_to(PROJECT_ROOT) if path.is_relative_to(PROJECT_ROOT) else path

    return shown
