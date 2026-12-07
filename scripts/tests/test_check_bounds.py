"""Tests for scripts/check_bounds.py — the no-ceiling report."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Final

SCRIPT: Final[Path] = Path(__file__).resolve().parents[1] / "check_bounds.py"

# A one-project workspace with one requirement of each kind the report must tell apart.
PYPROJECT: Final[str] = """\
[project]
name = "demo"
version = "0.1.0"
dependencies = [
    "requests>=2.34.2",   # 1.x+, no ceiling   -> runnable `uv add` command
    "ruff>=0.4",          # 0.x,  no ceiling   -> commented warning only
    "pydantic~=2.13",     # `~=` caps at <3.0  -> already bounded, not reported
]
"""

LOCK: Final[str] = """\
version = 1

[[package]]
name = "requests"
version = "2.34.2"

[[package]]
name = "ruff"
version = "0.16.7"

[[package]]
name = "pydantic"
version = "2.13.5"
"""


def _report(tmp_path: Path) -> str:
    """Run the script in a throwaway workspace and return what it prints."""
    (tmp_path / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
    (tmp_path / "uv.lock").write_text(LOCK, encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        capture_output=True,
        text=True,
        check=True,
        cwd=tmp_path,  # the script reads pyproject.toml / uv.lock from the cwd
    )
    return result.stdout


def test_zero_x_gets_a_warning_never_a_runnable_command(tmp_path: Path) -> None:
    """The regression that broke ruff: no copy-pasteable `<0.17` command for a 0.x package."""
    out = _report(tmp_path)
    runnable = [line for line in out.splitlines() if line.startswith("uv add")]
    assert not any("ruff" in line for line in runnable)
    assert "⚠ 0.x" in out
    assert '"ruff>=0.4,<1.0"' in out  # the tool option is offered, commented out


def test_one_x_and_up_still_get_a_command(tmp_path: Path) -> None:
    """Packages at 1.0+ keep the ready-to-run `<next major>` command."""
    out = _report(tmp_path)
    assert 'uv add "requests>=2.34.2,<3.0" --no-sync' in out.splitlines()


def test_compatible_release_counts_as_bounded(tmp_path: Path) -> None:
    """`~=` already sets a ceiling, so it must not be reported (was checked as `-=`)."""
    out = _report(tmp_path)
    assert "pydantic" not in out
    assert out.rstrip().endswith(
        "2 requirement(s) without an upper bound: 1 with a command, "
        "1 0.x needing a hand-picked ceiling (⚠ above)."
    )
