#!/usr/bin/env python3
"""Build `.claude/rules/*.md` from the canonical `.github/docs/prompts/rules/*.md` sources.

WHY THIS SCRIPT EXISTS
----------------------
`.claude/rules/*.md` files do **not** expand `@path` imports. Probed directly on
2026-09-22 (ADR-0009): a stub whose only content was

    Streamlit structure, masking at display boundaries.
    @.cursor/rules/streamlit-patterns.mdc

was injected into context verbatim after a matching Read — the import line arrived
as literal text and the `.mdc` body never loaded. Rewriting the path as
`@../../.cursor/rules/streamlit-patterns.mdc` produced the same literal line, so the
cause is the mechanism, not the path. Claude Code documents `@path` imports for
CLAUDE.md and AGENTS.md only; the `.claude/rules/` section never claims them.

So rules cannot share a body by reference. They share it by **generation** instead —
the same shape as `.claude/agents/` via `build_claude_agents.py`, and
`architecture.dsl` -> Mermaid via `make diagrams`: one model source, rendered out to a
committed artifact that is never hand-edited.

  Rule body    ->  .github/docs/prompts/rules/<name>.md   (edit this)
  Scoping      ->  the `globs:` field in that file (edit this)
  Output       ->  .claude/rules/<name>.md         (never edit)

The source frontmatter keeps the field names Cursor introduced (`description`, `globs`,
`alwaysApply`); since ADR-0013 they are this repo's own schema, read only by this script
and stripped by `build_opencode_agents.py`. `globs:` becomes Claude Code's `paths:`.
`alwaysApply: true` has no `paths:` counterpart — a Claude rule with no `paths` field
loads unconditionally, which is the same semantics, so the field is simply omitted.

The sources moved out of `.cursor/rules/*.mdc` when Cursor was retired (ADR-0013,
CORRECTION 69). `.cursor/` is gitignored now, so a rule edited there by habit would be
ignored without a word; `retired_sources()` turns that into an error instead.

Usage:
    python3 scripts/build_claude_rules.py            # write the files
    python3 scripts/build_claude_rules.py --check    # fail if out of date (CI, pre-commit)
    python3 scripts/build_claude_rules.py --list     # show the source -> output mapping
"""

# =============================================================================
# IMPORTS
# =============================================================================

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Final

# =============================================================================
# MODULE CONFIGURATION
# =============================================================================
# =====================================================
# Constants
# =====================================================

ROOT: Final[Path] = Path(__file__).resolve().parents[1]
SOURCE_DIR: Final[Path] = ROOT / ".github" / "docs" / "prompts" / "rules"
# Where the sources lived until ADR-0013. Checked only to refuse a stale copy.
RETIRED_DIR: Final[Path] = ROOT / ".cursor" / "rules"
OUTPUT_DIR: Final[Path] = ROOT / ".claude" / "rules"

# Rule files that are deliberately NOT mirrored into Claude Code.
#
# learning-mode: the `learn` output style Reads `.github/docs/prompts/rules/learning-mode.md` at
# session start (its claude-delta says so; build_claude_agents.py does not inline it).
# Mirroring it here would load it into every session as well, since it has no globs.
#
# Because a frozenset can never change, Python can safely give it a permanent fingerprint
# (a hash). Anything hashable can be a dictionary key or live inside another set.
EXCLUDE: frozenset[str] = frozenset({"learning-mode"})

BANNER: str = (
    "<!-- GENERATED FILE — DO NOT EDIT.\n"
    "     Body:    .github/docs/prompts/rules/{name}.md\n"
    "     Scoping: the `globs:` field in that file\n"
    "     Rebuild: make claude-rules\n"
    "\n"
    "     `.claude/rules/` does not expand @path imports (ADR-0009), so this file\n"
    "     carries a full copy of the rule body rather than a pointer to it.\n"
    "-->\n"
)


class RuleError(Exception):
    """A source rule file cannot be rendered."""


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================


def _unquote(value: str) -> str:
    """Strip one layer of matching single or double quotes."""
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


# =============================================================================
# CORE FUNCTIONS
# =============================================================================


def split_frontmatter(text: str, source: Path) -> tuple[str, str]:
    """Split a rule source into its YAML frontmatter and its body.

    Parameters
    ----------
    text : str
        Full contents of the source file.
    source : Path
        Path used in error messages.

    Returns
    -------
    tuple of (str, str)
        ``(frontmatter, body)``. Frontmatter is an empty string when the file has
        none, in which case the whole file is the body.

    Raises
    ------
    RuleError
        If the file opens a frontmatter block and never closes it.
    """
    if not text.startswith("---"):
        return "", text

    end = text.find("\n---", 3)
    if end < 0:
        raise RuleError(f"{source}: frontmatter opened with --- but never closed")

    frontmatter = text[3:end]
    body = text[end + 4 :].lstrip("\n")
    return frontmatter, body


def parse_globs(frontmatter: str, source: Path) -> tuple[list[str], bool]:
    """Read the `globs:` and `alwaysApply:` fields out of a rule's frontmatter.

    Deliberately a small hand parser rather than PyYAML: this runs in pre-commit,
    where a third-party import would be one more thing that can break the commit
    path. The frontmatter is flat and covers only the three forms below.

    Supported `globs:` forms::

        globs: ["app/**/*.py", "pages/**/*.py"]     # inline list
        globs: app/**/*.py, pages/**/*.py           # comma-separated scalar
        globs:                                      # block list
          - "app/**/*.py"
          - "pages/**/*.py"

    Parameters
    ----------
    frontmatter : str
        Text between the `---` fences.
    source : Path
        Path used in error messages.

    Returns
    -------
    tuple of (list of str, bool)
        ``(globs, always_apply)``. ``globs`` is empty when the field is absent or
        blank.

    Raises
    ------
    RuleError
        If `alwaysApply` holds something other than a boolean.
    """
    globs: list[str] = []
    always_apply = False
    in_block_list = False

    for raw_line in frontmatter.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue

        # A new top-level key ends any block list we were collecting.
        is_top_level_key = not line.startswith((" ", "\t", "-")) and ":" in line
        if is_top_level_key:
            in_block_list = False

        if in_block_list:
            item = line.strip()
            if item.startswith("-"):
                globs.append(_unquote(item[1:].strip()))
                continue
            in_block_list = False

        if line.startswith("globs:"):
            value = line[len("globs:") :].strip()
            if not value:
                in_block_list = True
            elif value.startswith("["):
                inner = value.strip("[]")
                globs.extend(_unquote(part.strip()) for part in inner.split(",") if part.strip())
            else:
                globs.extend(_unquote(part.strip()) for part in value.split(",") if part.strip())
        elif line.startswith("alwaysApply:"):
            value = line[len("alwaysApply:") :].strip().lower()
            if value not in {"true", "false"}:
                raise RuleError(f"{source}: alwaysApply must be true or false, got {value!r}")
            always_apply = value == "true"

    return [g for g in globs if g], always_apply


def render(source: Path) -> str:
    """Render one rule source file into its `.claude/rules/` output text.

    Parameters
    ----------
    source : Path
        Path to a `.github/docs/prompts/rules/<name>.md` file.

    Returns
    -------
    str
        Complete file content: optional `paths:` frontmatter, the generated-file
        banner, then the rule body verbatim.

    Raises
    ------
    RuleError
        If the source body is empty, or its frontmatter is malformed.
    """
    name = source.stem
    frontmatter, body = split_frontmatter(source.read_text(encoding="utf-8"), source)
    globs, always_apply = parse_globs(frontmatter, source)

    body = body.rstrip()
    if not body:
        raise RuleError(f"{source}: body is empty, nothing to mirror")

    parts: list[str] = []

    # alwaysApply rules get no `paths` field: a Claude rule without one loads
    # unconditionally, which is exactly what alwaysApply means in the source.
    if globs and not always_apply:
        rendered = "\n".join(f'  - "{glob}"' for glob in globs)
        parts.append(f"---\npaths:\n{rendered}\n---\n\n")
    elif not globs and not always_apply:
        # No scoping information at all. Loading unconditionally is the safe
        # failure — a rule that never loads is worse than one that always does.
        print(
            f"note: {source.name} has neither globs nor alwaysApply; "
            "the generated rule will load unconditionally",
            file=sys.stderr,
        )

    parts.append(BANNER.format(name=name))
    parts.append("\n" + body + "\n")
    return "".join(parts)


def sources() -> list[Path]:
    """Return the rule sources to mirror, sorted, with EXCLUDE applied."""
    if not SOURCE_DIR.is_dir():
        raise RuleError(f"{SOURCE_DIR} does not exist")
    return [p for p in sorted(SOURCE_DIR.glob("*.md")) if p.stem not in EXCLUDE]


def retired_sources() -> list[Path]:
    """Return rule files still sitting in the retired `.cursor/rules/` location.

    `.cursor/` is gitignored since ADR-0013, so an edit made there out of habit is
    never committed and never rebuilt. Reporting it is the only way it gets noticed.
    """
    if not RETIRED_DIR.is_dir():
        return []
    return sorted(RETIRED_DIR.glob("*.mdc"))


def orphans(expected: set[Path]) -> list[Path]:
    """Return generated-looking outputs that no longer have a source.

    Only files carrying the generated banner are reported, so a hand-written rule
    that lives solely in `.claude/rules/` is never flagged.
    """
    if not OUTPUT_DIR.is_dir():
        return []
    found: list[Path] = []
    for path in sorted(OUTPUT_DIR.glob("*.md")):
        if path in expected:
            continue
        if "GENERATED FILE — DO NOT EDIT" in path.read_text(encoding="utf-8"):
            found.append(path)
    return found


# =============================================================================
# MAIN FUNCTION
# =============================================================================


def main(argv: list[str] | None = None) -> int:
    """Write or verify every generated rule file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 if any file is stale",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="print the source -> output mapping",
    )
    args = parser.parse_args(argv)

    try:
        source_files = sources()
    except RuleError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if not source_files:
        print(f"ERROR: no rule files found in {SOURCE_DIR}", file=sys.stderr)
        return 1

    if stale_copies := retired_sources():
        print(
            f"ERROR: rule files in the retired {RETIRED_DIR.relative_to(ROOT)}/ "
            f"(ADR-0013). Edit {SOURCE_DIR.relative_to(ROOT)}/ instead, then delete these:",
            file=sys.stderr,
        )
        for path in stale_copies:
            print(f"  {path.relative_to(ROOT)}", file=sys.stderr)
        return 1

    # Render everything before writing anything: a malformed source must not leave
    # half the rules directory regenerated and half stale.
    rendered: list[tuple[Path, Path, str]] = []
    for source in source_files:
        out_path = OUTPUT_DIR / f"{source.stem}.md"
        try:
            rendered.append((source, out_path, render(source)))
        except RuleError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            print("nothing was written", file=sys.stderr)
            return 1

    expected = {out_path for _, out_path, _ in rendered}

    if args.list:
        for source, out_path, content in rendered:
            scope = "paths-scoped" if content.startswith("---") else "unconditional"
            print(f"{source.relative_to(ROOT)} -> {out_path.relative_to(ROOT)}    [{scope}]")
        return 0

    left_over = orphans(expected)

    if args.check:
        stale = [
            str(out_path.relative_to(ROOT))
            for _, out_path, content in rendered
            if (out_path.read_text(encoding="utf-8") if out_path.exists() else "") != content
        ]
        failed = False
        if stale:
            print("STALE - run `make claude-rules`:", file=sys.stderr)
            for stale_path in stale:
                print(f"  {stale_path}", file=sys.stderr)
            failed = True
        if left_over:
            # A generated rule whose source is gone still loads into every Claude
            # Code session, so this is a failure rather than a warning.
            print(
                "ORPHANED - generated rule files with no source. Delete them:",
                file=sys.stderr,
            )
            for orphan_path in left_over:
                print(f"  {orphan_path.relative_to(ROOT)}", file=sys.stderr)
            failed = True
        if failed:
            return 1
        print("all generated rule files are up to date")
        return 0

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for _, out_path, content in rendered:
        out_path.write_text(content, encoding="utf-8")
        print(f"wrote {out_path.relative_to(ROOT)}")

    if left_over:
        print(
            "WARNING: generated rule files with no matching source "
            "(delete them by hand if the source was removed):",
            file=sys.stderr,
        )
        for orphan_path in left_over:
            print(f"  {orphan_path.relative_to(ROOT)}", file=sys.stderr)
    return 0


# =============================================================================
# MAIN GUARD
# =============================================================================


if __name__ == "__main__":
    sys.exit(main())
