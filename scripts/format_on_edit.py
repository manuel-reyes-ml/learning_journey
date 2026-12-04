"""Format one file after an OpenCode edit, using the commit's own ruff-format hook.

WHY THIS SCRIPT EXISTS
----------------------
OpenCode formats a file after its `write`, `edit` and `patch` tools change it, once
`formatter` is set in `opencode.jsonc`. Its built-in `ruff` formatter would run
whatever `ruff` is on PATH, on every `.py` file in the repository. That differs from
the commit gate in two ways:

  Version  ->  the gate runs the ruff pinned by the hook's `rev:` in
               .pre-commit-config.yaml, which can differ from PATH or uv.lock.
  Scope    ->  the gate formats only the paths in the hook's `files:` regex. Course
               exercises outside it are not ruff-formatted, and OpenCode reformats the
               WHOLE file, not just the edited lines (opencode#14450).

So this script runs that same hook on the one file: `pre-commit run ruff-format
--files <path>`. Version and scope then come from one place, and a file the gate would
skip is skipped here too. With `--files`, pre-commit does not stash unstaged changes,
so the agent's work in other files is never touched.

Format only. `ruff check --fix` stays at commit time: run in the middle of a task it
can delete an import the agent added for code it has not written yet (F401).

Usage (OpenCode passes the absolute path):
    python3 scripts/format_on_edit.py /abs/path/to/file.py
"""

# =============================================================================
# IMPORTS
# =============================================================================

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Final

# =============================================================================
# MODULE CONFIGURATION
# =============================================================================

ROOT: Final[Path] = Path(__file__).resolve().parents[1]
HOOK_ID: Final[str] = "ruff-format"
COMMAND: Final[tuple[str, ...]] = ("uv", "run", "--no-sync", "pre-commit", "run", HOOK_ID)

# pre-commit exits 1 both when a hook FAILED and when it only rewrote files. These
# two lines (pre_commit/commands/run.py) tell the cases apart.
MODIFIED_MARK: Final[str] = "- files were modified by this hook"
FAILED_MARK: Final[str] = "- exit code:"

# =============================================================================
# CORE FUNCTIONS
# =============================================================================


def repo_relative(path: str, root: Path = ROOT) -> str | None:
    """Return `path` relative to the repository root, or None if it lies outside.

    pre-commit matches a hook's `files:` regex against the name exactly as given, and
    the regex is anchored at the repo root (`^(foundations/|scripts/|...)`), so an
    absolute path would never match and every file would be skipped.
    """
    try:
        return Path(path).resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None


def formatted_ok(returncode: int, output: str) -> bool:
    """Decide whether a pre-commit run succeeded from OpenCode's point of view.

    Passed, skipped (outside the hook's scope) and "files were modified" are all
    success: the file is now in the state the commit gate wants. Only a hook that
    exited non-zero — ruff could not parse the file, say — is a failure.
    """
    if returncode == 0:
        return True
    return MODIFIED_MARK in output and FAILED_MARK not in output


# =============================================================================
# MAIN FUNCTION
# =============================================================================


def main(argv: list[str] | None = None) -> int:
    """Run the commit's ruff-format hook on one file; return a process exit code."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: format_on_edit.py <file>", file=sys.stderr)
        return 2

    relative = repo_relative(args[0])
    if relative is None:
        return 0  # outside the repository: not ours to format

    try:
        result = subprocess.run(
            [*COMMAND, "--files", relative],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        print(f"format_on_edit: could not run pre-commit: {exc}", file=sys.stderr)
        return 1

    output = result.stdout + result.stderr
    if formatted_ok(result.returncode, output):
        return 0
    print(output.strip(), file=sys.stderr)
    return 1


# =============================================================================
# MAIN GUARD
# =============================================================================


if __name__ == "__main__":
    sys.exit(main())
