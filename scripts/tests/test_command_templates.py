"""Tests for the slash-command wrappers in `.claude/skills/` and `.opencode/commands/`.

Each command has one shared body and a thin wrapper per harness (ADR-0003). A wrapper with a
mistake raises no error: the model just starts with less than it should. These tests need no
model and no network.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Final

import pytest

ROOT: Final[Path] = Path(__file__).resolve().parents[2]
BODIES: Final[Path] = ROOT / ".github" / "docs" / "prompts" / "commands"
SKILLS: Final[Path] = ROOT / ".claude" / "skills"
WRAPPERS: Final[Path] = ROOT / ".opencode" / "commands"
COMMANDS: Final[list[str]] = sorted(path.stem for path in BODIES.glob("*.md"))

# A bang right before a backtick runs as shell in both harnesses, even inside a comment.
SHELL: Final[re.Pattern[str]] = re.compile(r"!`([^`]*)`")

# What the user typed replaces these anywhere in a wrapper, comments included.
PLACEHOLDER: Final[re.Pattern[str]] = re.compile(r"\$(?:ARGUMENTS|\d)")
SCRIPT: Final[re.Pattern[str]] = re.compile(
    r"bash (?P<path>\.github/scripts/\w+\.sh)(?: \$ARGUMENTS)?"
)

# fullmatch(): the whole text must fit, with nothing extra. - Match or None
# match(): the text must start with it; anything can follow. - Match or None
# search(): it can be anywhere; you get the first one. - First Match or None
# findall(): it can be anywhere; you get all of them. - List([] if none)


def _texts(command: str) -> dict[str, str]:
    """Return both wrappers of one command, by harness."""
    return {
        "claude": (SKILLS / command / "SKILL.md").read_text(encoding="utf-8"),
        "opencode": (WRAPPERS / f"{command}.md").read_text(encoding="utf-8"),
    }


def _header(text: str, key: str) -> str:
    """Return one value from a wrapper's header, or an empty string."""
    header = text.split("---\n")[1]
    match = re.search(rf"^{key}:\s*(.*)$", header, re.MULTILINE)
    return match.group(1) if match else ""


def test_every_command_has_a_wrapper_in_both_harnesses() -> None:
    assert COMMANDS
    assert sorted(path.parent.name for path in SKILLS.glob("*/SKILL.md")) == COMMANDS
    assert sorted(path.stem for path in WRAPPERS.glob("*.md")) == COMMANDS


@pytest.mark.parametrize("command", COMMANDS)
def test_a_wrapper_runs_its_script_and_then_loads_its_body(command: str) -> None:
    """Exactly two live lines. A third one is a comment that turned into a command."""
    for harness, text in _texts(command).items():
        lines = SHELL.findall(text)
        assert len(lines) == 2, f"{harness}: {lines}"
        script = SCRIPT.fullmatch(lines[0])
        assert script, f"{harness}: {lines[0]}"
        assert (ROOT / script["path"]).is_file(), f"{harness}: {script['path']} is missing"
        assert lines[1] == f"cat .github/docs/prompts/commands/{command}.md", harness


@pytest.mark.parametrize("command", COMMANDS)
def test_both_harnesses_run_the_same_lines(command: str) -> None:
    """`/labels owner/repo` changed the wrong repo while only one wrapper passed it on."""
    claude, opencode = _texts(command).values()
    assert SHELL.findall(claude) == SHELL.findall(opencode)


@pytest.mark.parametrize("command", COMMANDS)
def test_the_arguments_only_go_to_the_script(command: str) -> None:
    """Anywhere else, the placeholder swallows what the user typed after the command."""
    for harness, text in _texts(command).items():
        assert not PLACEHOLDER.search(SHELL.sub("", text)), harness


@pytest.mark.parametrize("command", COMMANDS)
def test_claude_may_run_the_script_without_asking(command: str) -> None:
    text = _texts(command)["claude"]
    script = SCRIPT.fullmatch(SHELL.findall(text)[0])
    assert script
    assert f"Bash(bash {script['path']}:*)" in _header(text, "allowed-tools")
    assert "Bash(cat:*)" in _header(text, "allowed-tools")


@pytest.mark.parametrize("command", COMMANDS)
def test_a_forked_command_runs_on_an_agent_from_this_repo(command: str) -> None:
    """Claude Code's own Plan and Explore agents start without AGENTS.md (ADR-0015)."""
    text = _texts(command)["claude"]
    if _header(text, "context") == "fork":
        agent = _header(text, "agent")
        assert (ROOT / ".claude" / "agents" / f"{agent}.md").is_file(), agent or "no agent set"
