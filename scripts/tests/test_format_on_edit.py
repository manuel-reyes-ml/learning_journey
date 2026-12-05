"""Tests for scripts/format_on_edit.py — the OpenCode format-on-edit wrapper."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Final

import pytest

SCRIPT: Final[Path] = Path(__file__).resolve().parents[1] / "format_on_edit.py"


def _load() -> ModuleType:
    # scripts/ is not a package, so load the module from its path.
    spec = importlib.util.spec_from_file_location("format_on_edit", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fmt = _load()


def test_repo_relative_turns_an_absolute_path_into_the_hook_form(tmp_path: Path) -> None:
    target = tmp_path / "scripts" / "x.py"
    assert fmt.repo_relative(str(target), root=tmp_path) == "scripts/x.py"


def test_repo_relative_rejects_a_path_outside_the_repository(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    assert fmt.repo_relative(str(tmp_path / "elsewhere.py"), root=repo) is None


@pytest.mark.parametrize(
    ("returncode", "output", "expected"),
    [
        pytest.param(0, "ruff format......Passed", True, id="passed"),
        pytest.param(
            0, "ruff format......(no files to check)Skipped", True, id="skipped-out-of-scope"
        ),
        pytest.param(
            1,
            "ruff format......Failed\n- hook id: ruff-format\n- files were modified by this hook",
            True,
            id="reformatter",
        ),
        pytest.param(
            1,
            "ruff format......Failed\n- hook id: ruff-format\n- exit code: 2\n"
            "error: Failed to parse x.py",
            False,
            id="parse-error",
        ),
        pytest.param(1, "uv: command not found", False, id="no-tool"),
    ],
)
def test_formatted_ok_separates_a_rewrite_from_a_failure(
    returncode: int, output: str, expected: bool
) -> None:
    assert fmt.formatted_ok(returncode, output) is expected


def test_main_skips_a_file_outside_the_repository_without_running_anything(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def boom(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("pre-commit must not run for a file outside the repo")

    monkeypatch.setattr(fmt.subprocess, "run", boom)
    assert fmt.main([str(tmp_path / "outside.py")]) == 0


def test_main_rejects_a_missing_argument() -> None:
    assert fmt.main([]) == 2
