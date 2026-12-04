---
paths:
  - "**/provenance*.py"
  - "**/manifest*.py"
  - "**/cache*.py"
  - "**/events*.py"
  - "**/intake*.py"
  - "runs/**"
  - "reports/**"
---

<!-- GENERATED FILE — DO NOT EDIT.
     Body:    .github/docs/prompts/rules/provenance.md
     Scoping: the `globs:` field in that file
     Rebuild: make claude-rules

     `.claude/rules/` does not expand @path imports (ADR-0009), so this file
     carries a full copy of the rule body rather than a pointer to it.
-->

# Provenance — the Records That Prove a Number

> **Status: ACCEPTED (Nov 30 2026 — D8).** Collects the provenance patterns
> the scopes require but no rule held: AFC #13 (cache + manifest), Crucible §12.1 (B)
> (manifests, overfitting ledger, live reconciliation), PostCheck Week 7 (artifacts and
> event log) and ADR-003 (content-hash intake). Split from `observability.md` so the
> logging rule — loaded globally in OpenCode — stays lean.
>
> Verified Nov 30 2026 (Python 3.14, pydantic 2.12): the manifest module passes
> `mypy --strict` and `ruff`; its test is in `testing-and-eval.md` § Provenance tests.

---

## 🧾 Three Kinds of Records — Logs, Provenance, Domain Events

> From the Crucible §12.1 split, AFC #13 and PostCheck Week 7. Operational logs help you
> *debug what happened*; provenance *proves which code, data and model produced a number*;
> domain events *are* the business history. Mixing them — e.g. a ledger in gitignored
> `logs/` — quietly destroys the audit trail.

| | Operational logs | Provenance artifacts | Domain event log |
|---|---|---|---|
| Examples | the JSONL above | `runs/<run_id>/manifest.json`; report headers; Crucible overfitting ledger | PostCheck review events → `stg_review_events` |
| Lifetime | disposable | durable; published runs committed | durable; the system of record |
| Where | `logs/` (gitignored) | `runs/`, `reports/` | append-only JSONL → SQLite/DuckDB |
| Written by | structlog | explicit code, atomically | explicit code, Pydantic-validated |
| PII | scrubbed | none by construction (hashes, ids, counts) | minimised; synthetic only in public repos |
| Tested by | redaction + output tests | manifest/header tests | schema + idempotency tests |

### Run manifest

Every run that produces a published number writes one manifest. AFC: git SHA, lock hash,
config/dataset/prompt hashes, model IDs, seeds, cost. Crucible: run_id, git SHA,
config hash, data-snapshot version, seeds.

```python
# src/observability/provenance.py
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def sha256_json(obj: Any) -> str:
    """Stable hash of config/params: same content -> same key, any key order."""
    canonical = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)
    return sha256_bytes(canonical.encode())


def run_git(*args: str) -> str:
    # Fixed argv, no shell, no user input: the S603/S607 findings do not apply here.
    done = subprocess.run(["git", *args], capture_output=True, text=True, check=True)  # noqa: S603, S607
    return done.stdout.strip()


def git_state() -> tuple[str, bool]:
    return run_git("rev-parse", "HEAD"), bool(run_git("status", "--porcelain"))


class RunManifest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: int = 1
    run_id: str
    command: str
    started_at: datetime
    finished_at: datetime | None = None
    status: str = "running"  # running | succeeded | failed
    git_sha: str
    git_dirty: bool  # a dirty tree means the SHA does not fully describe the code
    lock_sha256: str  # uv.lock: the exact dependency set
    python: str = Field(default_factory=platform.python_version)
    config_sha256: str
    inputs: dict[str, str] = {}  # logical name -> sha256 of the bytes read
    prompts: dict[str, str] = {}  # prompt name -> sha256 of the template text
    models: dict[str, str] = {}  # role -> exact model id, never an alias
    seeds: dict[str, int] = {}
    counts: dict[str, int] = {}  # rows in / out / excluded
    cost_usd: float | None = None  # LLM spend for the run (synthetic data only)


def write_manifest(manifest: RunManifest, runs_dir: Path = Path("runs")) -> Path:
    """Atomic write: a reader never sees half a manifest, a crash never leaves one."""
    target = runs_dir / manifest.run_id / "manifest.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=target.parent, delete=False, suffix=".tmp"
    ) as tmp:
        tmp.write(manifest.model_dump_json(indent=2))
        tmp.flush()
        os.fsync(tmp.fileno())
    Path(tmp.name).replace(target)  # atomic on the same filesystem
    return target


def now() -> datetime:
    return datetime.now(UTC)
```

**Rules**
- Write the manifest at start (`status="running"`) and rewrite it at the end
  (`model_copy(update={...})` + `write_manifest`) — a crashed run still leaves evidence.
- **Hashes, ids and counts only** — never values. A manifest is safe to commit by
  construction (the deposition test: no dollar figures, participant or client data).
- `git_dirty=True` on a published run is a review finding: the SHA does not describe
  the code that ran.
- `models` holds the exact dated model ID returned by the API, not the alias you asked for.
- Every number in a README or report traces to a `run_id`, and the manifest beside it
  says how to regenerate it (AFC: "from cache").
- **Report headers** carry the same provenance in one line — agent version, rule-pack
  version, prompt hash, SOP version (PostCheck) — and a test asserts it
  (`test_report_header_carries_agent_rulepack_and_prompt_version`).
- Rendered exports (PDF, HTML, `docs/diagrams/`) are **regenerated, never hand-edited**.

### Domain event log (append-only)

PostCheck's review events are facts, not diagnostics: one Pydantic model per event type,
`schema_version` on every row, appended to JSONL and loaded into SQLite/DuckDB, shaped for
the dbt staging models (`stg_review_events`, `stg_verification_items`). Never rewrite a
past event — a correction is a new event that references the old one.

### Content-addressed keys: caches and idempotency

The same `sha256` helpers give three production patterns from the scopes:

- **LLM response cache (AFC):** key = `sha256_json({provider, model, params,
  prompt_sha256, input_sha256})` → `.cache/llm/<key>.json`. Same inputs → same key →
  byte-identical re-run at $0. `params` holds whatever sampling settings the provider
  still accepts — Claude's API no longer takes `temperature` (`ai-sdk-patterns.md`), so
  for Claude the cache, not temperature 0, is the reproducibility control. The cache is
  gitignored; the published run's cache files ship as a release asset (AFC #19).
- **Download cache (AFC):** keyed by the accession number, storing the bytes plus their
  `sha256`. A cache hit never touches the network — a test asserts it (no HTTP mock is
  called). Gitignored and rebuildable from the manifest.
- **Intake idempotency (PostCheck ADR-003):** the key is the `sha256` of the file
  **bytes**, never the path (a renamed re-upload is the same packet). Claim-once with a
  lease: a worker claims the key with an expiry; a crashed worker's lease lapses and the
  packet is retried; a finished key is never processed twice. File-system events are a
  hint; a periodic poll is the floor that guarantees nothing is missed.
