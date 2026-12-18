"""Tests for scripts/format_on_edit.py — the OpenCode format-on-edit wrapper."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Final

import pytest

SCRIPT: Final[Path] = Path(__file__).resolve().parents[1] / "format_on_edit.py"


# A normal import does two things: it creates the module, and it records it in sys.modules
# (Python's list of loaded modules, by name) before running the module's code. When you load a
# file by its path, you have to do the second step yourself. Your loader can't run without it,
# because a @dataclass looks itself up there. Because the decorators run while the module's code
# runs, so the module has to be registered first.
#
# A normal import format_on_edit only works if the file is on sys.path or inside a package. scripts/
# is neither, so the code does by hand the three steps that import normally does for you:
# 1)FIND -> 2)CREATE -> 3)ADD TO SYS -> 4)EXECUTE
def _load() -> ModuleType:
    # 1) This makes a ModuleSpec, which is a description of the module: its name ("format_on_edit"),
    #    where it lives (SCRIPT), and which loader can read it (SourceFileLoader for a .py file).
    #    Nothing runs yet. Python just looks at the path.
    spec = importlib.util.spec_from_file_location("format_on_edit", SCRIPT)

    # Guard. spec_from_file_location returns None when it can't tell what kind of file it was given,
    # for example a file without a .py extension. The assert fails early with a clear error instead
    # of a confusing AttributeError later. It also tells the type checker that spec isn't None.
    assert spec and spec.loader

    # 2) This makes an empty module object, an instance of types.ModuleType. It has __name__,
    #    __file__ and __spec__ set, but none of your functions yet. Its namespace
    #    (module.__dict__) is almost empty.
    module = importlib.util.module_from_spec(spec)

    sys.modules[spec.name] = module

    # 4) The loader reads the source, compiles it, and runs the whole file top to bottom using
    #    module.__dict__ as its global namespace. Every def, class, constant or import at the top
    #    level of the file becomes a key in that dict. This is the step that fills in the module.
    spec.loader.exec_module(module)

    return module


# Now fmt is a fully loaded module, just as if you had written import format_on_edit as fmt.
# Large projects use the same four lines.
# __name__ is "format_on_edit", not "__main__". Any if __name__ == "__main__": block in the
# script won't run. That's what you want in a test: you get the functions without
# launching the CLI.
fmt = _load()

# A module is an object, and its attributes are stored in a plain dict:
# fmt.__dict__.keys()    # dict_keys(['__name__', '__file__', ..., 'main', 'run_ruff', ...])
# fmt.run_ruff           # looks up fmt.__dict__['run_ruff']
# getattr(fmt, "run_ruff")  # same thing


def test_repo_relative_turns_an_absolute_path_into_the_hook_form(tmp_path: Path) -> None:
    target = tmp_path / "scripts" / "x.py"

    # When exec_module ran def run_ruff(...), it stored that function in fmt.__dict__.
    # So fmt.run_ruff is a regular attribute lookup. No special mechanism is involved.
    #
    # It feels dynamic for one reason: VS Code and Pylance read your code without running it.
    # They can't follow exec_module, so fmt shows up as a plain ModuleType with no autocomplete,
    # and its attributes are typed as Any. Python doesn't care either way.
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
