"""Fail when a pre-commit hook pins a different version than uv.lock for the same tool.

Some tools live in two places. ruff runs as the `ruff-pre-commit` hook (pinned in
.pre-commit-config.yaml) and as the `ruff` package in uv.lock (what `make lint` and
VS Code run). Two versions of one formatter can format the same file differently,
so each such pair must name the same version.

Read-only on purpose: it reports drift and the fix, and never edits a file.
sync-with-uv was evaluated and rejected because it rewrites `rev:`, replacing the
SHA written by `pre-commit autoupdate --freeze` with a bare tag (verified against
sync-with-uv 0.6.0), which breaks the SHA-pin rule of roadmap CORRECTION 21.

Run from the repo root (wired as the `hook-versions-check` pre-commit hook):

    python3 scripts/check_hook_versions.py

Exit codes: 0 = aligned, 1 = drift or unverifiable pin, 2 = config or lock unreadable.
Standard library only, so the hook runs on any python3 >= 3.11 without the venv.
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path
from typing import Final

# Resolved from this file's location, NOT imported from learning_journey.paths:
# pre-commit runs this hook with the python3 on PATH (`language: system`), outside
# the workspace venv, where the learning_journey package does not exist. scripts/
# sits one level below the repo root, so the root is this file's grandparent.
PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[1]

CONFIG: Final[Path] = PROJECT_ROOT / ".pre-commit-config.yaml"
LOCK: Final[Path] = PROJECT_ROOT / "uv.lock"

# Hook repos whose package name differs from the repo's last URL segment.
# Any other repo falls back to that segment (".../kynan/nbstripout" -> "nbstripout").
# A repo whose package is not in uv.lock is skipped: the hook alone owns that version.
REPO_TO_PACKAGE: Final[dict[str, str]] = {
    "https://github.com/astral-sh/ruff-pre-commit": "ruff",
    "https://github.com/pre-commit/mirrors-mypy": "mypy",
    "https://github.com/psf/black-pre-commit-mirror": "black",
}

# "  - repo: https://github.com/astral-sh/ruff-pre-commit"
REPO_RE: Final[re.Pattern[str]] = re.compile(r"^\s*-\s*repo:\s*(?P<url>\S+)")
# "    rev: 38bfb07c...  # frozen: v0.17.1"  or  "    rev: v0.17.1"
REV_RE: Final[re.Pattern[str]] = re.compile(
    r"^\s*rev:\s*(?P<rev>\S+)(?:\s*#\s*frozen:\s*(?P<frozen>\S+))?"
)
SHA_RE: Final[re.Pattern[str]] = re.compile(r"^[0-9a-f]{40}$")


def normalize(version: str) -> str:
    """Return a version without quotes or a leading "v", lowercased.

    Parameters
    ----------
    version : str
        A tag or version string, e.g. "v0.17.1" or "'0.17.1'".

    Returns
    -------
    str
        e.g. "0.17.1".
    """
    return version.strip("'\"").lower().removeprefix("v")


def hook_pins(text: str) -> dict[str, str | None]:
    """Map each hook repo URL to the version it pins.

    Parameters
    ----------
    text : str
        Contents of .pre-commit-config.yaml.

    Returns
    -------
    dict[str, str | None]
        The `# frozen:` version for SHA pins, the tag itself for tag pins, and None for a
        bare SHA with no `# frozen:` comment (version unknowable without the network).
    """
    pins: dict[str, str | None] = {}
    url: str | None = None

    for line in text.splitlines():
        if match := REPO_RE.match(line):
            url = match["url"]
        elif url and (match := REV_RE.match(line)):
            rev, frozen = match["rev"].strip("'\""), match["frozen"]
            if frozen:
                pins[url] = normalize(frozen)
            elif SHA_RE.match(rev):
                pins[url] = None
            else:
                pins[url] = normalize(rev)
            url = None  # one rev per repo block
    return pins


def locked_versions(lock_text: str) -> dict[str, set[str]]:
    """Map each package in uv.lock to the set of versions locked for it.

    Parameters
    ----------
    lock_text : str
        Contents of uv.lock.

    Returns
    -------
    dict[str, set[str]]
        A set, because a forked resolution can lock more than one version of a package.
    """
    locked: dict[str, set[str]] = {}
    for package in tomllib.loads(lock_text).get("package", []):
        if "version" in package:
            locked.setdefault(package["name"], set()).add(package["version"])
    return locked


def main(argv: list[str] | None = None) -> int:
    """Compare hook pins with uv.lock and report any drift.

    Returns
    -------
    int
        Process exit code.
    """
    try:
        pins = hook_pins(CONFIG.read_text(encoding="utf-8"))
        locked = locked_versions(LOCK.read_text("utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        print(f"hook-versions-check: cannot read {CONFIG} or {LOCK}: {exc}", file=sys.stderr)
        return 2

    problems: list[str] = []
    fixes: list[str] = []
    for url, pinned in pins.items():
        package = REPO_TO_PACKAGE.get(url, url.rstrip("/").rsplit("/", 1)[-1])
        if package not in locked:
            continue  # tool not in uv.lock: nothing to drift from
        in_lock = ", ".join(sorted(locked[package]))
        if pinned is None:
            problems.append(f"  {package:<10} hook pinned to a bare SHA (no '# frozen:' comment)")
            fixes.append("  make hooks-update   # rewrites the pin with its '# frozen:' version")
        elif pinned not in locked[package]:
            problems.append(f"  {package:<10} hook v{pinned:<10} uv.lock {in_lock:<10}")
            fixes.append(
                f'   uv lock --upgrade-package "{package}=={pinned}"   # lock follows hook'
            )

    if not problems:
        return 0
    print("Hook versions drift from uv.lock:\n", file=sys.stderr)
    print("\n".join(problems), file=sys.stderr)
    print(
        "\nMake each pair match (docs/guides/DEPENDENCY_UPDATE_GUIDE.md §7f):",
        *fixes,
        "   If uv.lock is ahead of the hook instead: make hooks-update, then re-run.",
        sep="\n",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
