"""Tests for scripts/check_hook_versions.py — the hook ↔ uv.lock version-drift check."""

from __future__ import annotations

import ast
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Final

import pytest

SCRIPT: Final[Path] = Path(__file__).resolve().parents[1] / "check_hook_versions.py"

RUFF_REPO: Final[str] = "https://github.com/astral-sh/ruff-pre-commit"
SHA: Final[str] = "ef6cf06c079dd6b299dfc720b0f14400c9d168e1"


def test_imports_only_the_standard_library() -> None:
    """Guard the hook's runtime contract: stdlib only.

    pre-commit runs this script with `language: system`, i.e. the python3 on PATH,
    OUTSIDE the workspace venv. An import of a project package (learning_journey) or a
    third-party one passes every test here — pytest runs inside the venv — and then
    crashes in the hook with ModuleNotFoundError. Only reading the imports catches it.
    """
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    imported: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])
    non_stdlib = sorted(imported - set(sys.stdlib_module_names) - {"__future__"})
    assert non_stdlib == [], f"hook script must stay stdlib-only, found: {non_stdlib}"


def _config(rev_line: str) -> str:
    """Return a minimal .pre-commit-config.yaml with one ruff hook pinned by `rev_line`."""
    return f"repos:\n  - repo: {RUFF_REPO}\n    {rev_line}\n    hooks:\n      - id: ruff-check\n"


def _lock(ruff_version: str) -> str:
    """Return a minimal uv.lock that locks ruff at `ruff_version`."""
    return f'version = 1\n\n[[package]]\nname = "ruff"\nversion = "{ruff_version}"\n'


def _run(tmp_path: Path, config: str | None, lock: str | None) -> subprocess.CompletedProcess[str]:
    """Run the script as pre-commit does, inside a throwaway repo layout.

    The script finds the repo root from its own location (scripts/ -> parent), so a
    copy at tmp_path/scripts/ reads tmp_path's config and lock, never the real ones.
    """
    (tmp_path / "scripts").mkdir()
    shutil.copy(SCRIPT, tmp_path / "scripts" / SCRIPT.name)
    if config is not None:
        (tmp_path / ".pre-commit-config.yaml").write_text(config, encoding="utf-8")
    if lock is not None:
        (tmp_path / "uv.lock").write_text(lock, encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-I", str(tmp_path / "scripts" / SCRIPT.name)],
        capture_output=True,
        text=True,
        check=False,
        cwd=tmp_path.parent,  # deliberately not the repo root: the root comes from __file__
    )


@pytest.mark.parametrize(
    ("rev_line", "locked", "expected_exit", "expected_text"),
    [
        pytest.param(f"rev: {SHA} # frozen: v0.17.5", "0.17.5", 0, "", id="aligned-frozen-sha"),
        pytest.param("rev: v0.17.5", "0.17.5", 0, "", id="aligned-plain-tag"),
        pytest.param(
            f"rev: {SHA} # frozen: v0.17.5",
            "0.16.10",
            1,
            'uv lock --upgrade-package "ruff==0.17.5"',
            id="drift-prints-the-fix",
        ),
        pytest.param(f"rev: {SHA}", "0.17.5", 1, "bare SHA", id="bare-sha-is-unverifiable"),
    ],
)
def test_exit_code_and_message(
    tmp_path: Path, rev_line: str, locked: str, expected_exit: int, expected_text: str
) -> None:
    """Exit 0 when aligned, 1 with the fix when drifted or unverifiable."""
    result = _run(tmp_path, _config(rev_line), _lock(locked))
    assert result.returncode == expected_exit, result.stderr
    assert expected_text in result.stderr


def test_missing_lock_exits_2(tmp_path: Path) -> None:
    """An unreadable config or lock is exit 2 — a setup error, not drift."""
    result = _run(tmp_path, _config("rev: 0.17.5"), lock=None)
    assert result.returncode == 2
    assert "cannot read" in result.stderr
