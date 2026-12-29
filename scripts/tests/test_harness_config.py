"""Tests for the harness files that fail without a message: headers, rule links, hard stops."""

from __future__ import annotations

import json
import re
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Final

import pytest

ROOT: Final[Path] = Path(__file__).resolve().parents[2]
RULES: Final[Path] = ROOT / ".github" / "docs" / "prompts" / "rules"
LINKS: Final[Path] = ROOT / ".claude" / "rules"

# Read by the `learn` style. A link would load it into every Claude Code session.
NOT_LINKED: Final[frozenset[str]] = frozenset({"learning-mode"})

WITH_HEADER: Final[list[Path]] = sorted(
    [
        *ROOT.glob(".claude/agents/*.md"),
        *ROOT.glob(".claude/output-styles/*.md"),
        *ROOT.glob(".claude/skills/*/SKILL.md"),
        *ROOT.glob(".opencode/agents/*.md"),
        *RULES.glob("*.md"),
    ]
)


def _header(path: Path) -> list[str]:
    """Return the lines between the two `---` fences at the top of a file."""
    first, *rest = path.read_text(encoding="utf-8").splitlines()
    assert first == "---", f"{path.name} has no header"
    return rest[: rest.index("---")]


def _opencode_config() -> dict[str, Any]:
    """Read opencode.jsonc: drop the `//` comments, keep the ones inside strings."""
    text = (ROOT / "opencode.jsonc").read_text(encoding="utf-8")

    # The lambda gets one re.Match object per hit, and it's called again for each hit. On that
    # object, match[0] holds the full text found, while match[1] holds only what the first
    # capturing parentheses caught.
    #
    # Your pattern has two alternatives, and only the first has a capturing group:
    #   - ("(?:\\.|[^"\\])*") matches a quoted string and saves it in group 1. The (?:...)
    #     inside is non-capturing, so it doesn't count as a group.
    #   - //[^\n]* matches a comment up to the end of the line. Nothing is captured,
    #     so match[1] is None.
    # So match[1] or "" means: if it's a string, put it back unchanged; if it's a comment,
    # replace it with nothing.
    plain = re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*', lambda match: match[1] or "", text)
    config: dict[str, Any] = json.loads(plain)
    return config


# --- headers -----------------------------------------------------------------


@pytest.mark.parametrize("path", WITH_HEADER, ids=lambda path: str(path.relative_to(ROOT)))
def test_no_header_line_lost_its_indent(path: Path) -> None:
    """Claude Code skips an agent whose wrapped description isn't indented (ADR-0015)."""
    for line in _header(path):
        assert re.match(r"[A-Za-z][\w-]*:(\s|$)|\s|#|$", line), line


# --- rule links (ADR-0016) ---------------------------------------------------


def test_every_rule_is_linked_and_nothing_else_is_there() -> None:
    expected = {
        f"{path.name} -> ../../.github/docs/prompts/rules/{path.name}"
        for path in RULES.glob("*.md")
        if path.stem not in NOT_LINKED
    }
    found = {
        f"{path.name} -> {path.readlink() if path.is_symlink() else 'a copy, not a linl'}"
        for path in LINKS.glob("*.md")
    }
    assert found == expected


@pytest.mark.parametrize("path", sorted(RULES.glob("*.md")), ids=lambda path: path.stem)
def text_a_linked_rule_says_which_files_it_covers(path: Path) -> None:
    """Without `paths:`, Claude Code loads the rule into every session."""
    keys = {line.split(":")[0] for line in _header(path)}
    assert keys == ({"description"} if path.stem in NOT_LINKED else {"description", "paths"})


def test_no_rule_was_edited_in_the_retired_cursor_folder() -> None:
    """`.cursor/` is gitignored, so an edit made there never reaches a commit (ADR-0013)."""
    assert not list(ROOT.glob(".cursor/rules/*.mdc"))


# --- OpenCode hard stops (ADR-0014) ------------------------------------------


@pytest.mark.parametrize("agent", ["build", "build-hard", "build-gated"])
def test_every_hard_stop_of_a_builder_is_also_a_policy(agent: str) -> None:
    """A helper runs on its own rules, so a stop that only a builder has never reaches it."""
    config = _opencode_config()
    for rule in config["agents"][agent]["permissions"]:
        if rule["effect"] != "deny":
            continue
        example = f"{rule['action']}:{rule['resource'].replace('*', 'x')}"

        # p["resource"] holds a pattern, not a fixed name. == only matches identical text,
        # while fnmatchcase() understands wildcards, so one policy can cover many resources.
        matches = [p for p in config["policies"] if fnmatchcase(example, p["resource"])]
        assert matches, f"no policy covers {example}"
        assert matches[-1]["effect"] == "deny", f"a later policy lifts {example}"


def test_the_built_in_helpers_never_act_without_asking() -> None:
    agents = _opencode_config()["agents"]
    assert agents["explore"]["permissions"] == [
        {"action": "shell", "resource": "*", "effect": "deny"}
    ]
    assert agents["general"]["permissions"] == [
        {"action": "shell", "resource": "*", "effect": "ask"},
        {"action": "edit", "resource": "*", "effect": "ask"},
    ]
