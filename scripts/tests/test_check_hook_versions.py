"""Tests for scripts/check_hook_versions.py — the hook ↔ uv.lock version-drift check."""

from __future__ import annotations

import ast
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Final

import pytest

# ast (Abstract Syntax Tree) is Python's own parser. It reads source code into a
# tree of objects and executes nothing. You get the tree from the parse() helper,
# and every object in it inherits from ast.AST.

# shutil handles high-level file operations such as copying, moving and deleting folder trees.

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
    # Turns the script's text into a tree, with an ast.Module node at the root.
    tree = ast.parse(SCRIPT.read_text(encoding="utf-8"))
    imported: set[str] = set()

    # Yields every node in the tree, at any depth.
    for node in ast.walk(tree):
        # Matches import a.b, c. node.names is a list of aliases, and .split(".")[0]
        # keeps only the top-level package (os.path becomes os).
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        # Matches from x.y import z. level is an integer that gives the import level,
        # and 0 means an absolute import.
        # 'node.level == 0 and node.module' Skips relative imports such as from . import x,
        # which have level=1 and module=None.
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])

    # The test then subtracts sys.stdlib_module_names, the set of names of every top-level
    # standard-library module (Python 3.10+). Whatever remains is a non-stdlib import,
    # so the assertion fails.
    #
    # __future__ is now included in stdlib_module_names since Python 3.13 - documentation only.
    non_stdlib = sorted(imported - set(sys.stdlib_module_names) - {"__future__"})
    assert non_stdlib == [], f"hook script must stay stdlib-only, found: {non_stdlib}"


# import os.path, json        → Import      names=['os.path','json']
# from pathlib import Path    → ImportFrom  module='pathlib' level=0
# from . import sibling       → ImportFrom  module=None     level=1   (skipped)
# def f(): import requests    → Import      names=['requests']        (still caught!)
# The last line shows that ast.walk also finds imports hidden inside functions.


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

    # shutil.copy(src, dst) copies a file's contents and permission bits.
    # It does not copy timestamps; that is what copy2 is for.
    shutil.copy(SCRIPT, tmp_path / "scripts" / SCRIPT.name)
    if config is not None:
        (tmp_path / ".pre-commit-config.yaml").write_text(config, encoding="utf-8")
    if lock is not None:
        (tmp_path / "uv.lock").write_text(lock, encoding="utf-8")

    # sys.executable is the full path of the Python interpreter that is running right now.
    # Under pytest in your project, that is your venv's python, for example .venv/bin/python.
    # Using it instead of the bare word "python" means the child process runs on exactly the
    # same interpreter and version, whatever is on your PATH.
    return subprocess.run(
        # -I (isolated mode) keeps out the current folder, user site-packages and PYTHON* variables,
        # but not the venv's packages, which is why the AST check is also needed.
        [sys.executable, "-I", str(tmp_path / "scripts" / SCRIPT.name)],
        capture_output=True,  # collect stdout/stderr instead of printing them
        text=True,  # return str, not bytes
        check=False,  # a nonzero exit is NOT an exception; the test checks returncode itself
        cwd=tmp_path.parent,  # run from somewhere else, to prove the script doesn't depend on cwd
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
