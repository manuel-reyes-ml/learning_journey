# YAML — Reading, Writing and Validating Config Files

The configuration language behind every hook set, CI workflow, Compose stack and
dbt project in the portfolio. Written from the Docker/YAML coursework (Oct 2026)
and checked against this repo's own YAML: `.pre-commit-config.yaml`,
`.github/workflows/ci.yml` and `.github/ISSUE_TEMPLATE/config.yml`.

Every snippet and every error message in §4–§11 was actually run: PyYAML 6.0.3,
ruamel.yaml 0.19.1, yamllint 1.38.0, pre-commit-hooks `check-yaml`, Pydantic 2.13.

Companions:
- [`UV_GUIDE.md`](UV_GUIDE.md) — adding `pyyaml` to a project or workspace
  member, and installing `yamllint` as a global tool.
- [`PRE_COMMIT_GUIDE.md` §4](PRE_COMMIT_GUIDE.md#4-the-standard-config) — the
  `check-yaml` hook already in the standard config, and where a `yamllint` hook
  would go ([§10](#10-linting--check-yaml-vs-yamllint) below).
- [`DBT_GUIDE.md`](DBT_GUIDE.md) — dbt's config files are YAML with Jinja
  inside ([§7](#jinja-inside-yaml-dbt)).

---

## Contents

1. [The mental model](#1-the-mental-model)
2. [Where YAML shows up on the roadmap](#2-where-yaml-shows-up-on-the-roadmap)
3. [One-time setup](#3-one-time-setup)
4. [Syntax — the building blocks](#4-syntax--the-building-blocks)
5. [Lists of dictionaries — the dash rule](#5-lists-of-dictionaries--the-dash-rule)
6. [YAML ↔ Python ↔ JSON](#6-yaml--python--json)
7. [Type traps — when YAML guesses wrong](#7-type-traps--when-yaml-guesses-wrong)
8. [Anchors, aliases and merge keys](#8-anchors-aliases-and-merge-keys)
9. [Validating with Pydantic](#9-validating-with-pydantic)
10. [Linting — `check-yaml` vs `yamllint`](#10-linting--check-yaml-vs-yamllint)
11. [Troubleshooting — every error we reproduced](#11-troubleshooting--every-error-we-reproduced)
12. [Quick reference](#12-quick-reference)
13. [Production rules](#13-production-rules)
14. [Sources](#14-sources)

---

## 1. The mental model

YAML has only **three shapes**. Everything else is nesting them.

| YAML | Python | JSON | Looks like |
|---|---|---|---|
| **Mapping** | `dict` | `{}` object | `key: value` |
| **Sequence** | `list` | `[]` array | `- item` |
| **Scalar** | `str` · `int` · `float` · `bool` · `None` · `date` | string · number · `true`/`false` · `null` | `john`, `24`, `true`, `~` |

Two facts decide almost every bug you will hit:

- **Indentation *is* the structure.** No braces, no brackets. Spaces only, never
  tabs.
- **Unquoted scalars are guessed.** The parser decides whether `NO` is a string
  or `False`, and whether `3.10` is a version or the float `3.1`. Quotes turn
  the guessing off ([§7](#7-type-traps--when-yaml-guesses-wrong)).

YAML is a format for *humans editing config*. JSON is a format for *machines
exchanging data*. Since YAML 1.2, any valid JSON is also valid YAML.

---

## 2. Where YAML shows up on the roadmap

| File | Read by | When on the roadmap |
|---|---|---|
| `.pre-commit-config.yaml` | pre-commit | Now — every repo ([`PRE_COMMIT_GUIDE.md`](PRE_COMMIT_GUIDE.md)) |
| `.github/workflows/*.yml` | GitHub Actions | Now — the CI gate in every repo |
| `.github/ISSUE_TEMPLATE/*.yml`, `.github/dependabot.yml` | GitHub | Now |
| `compose.yaml` (legacy name `docker-compose.yml`) | Docker Compose | Containerization module · Structurizr Lite · local Postgres for DataVault |
| `dbt_project.yml`, `profiles.yml`, `packages.yml` + `package-lock.yml`, `models/**/*.yml` | dbt, with its own parser in v2. It's stricter than PyYAML: a config path that matches no models is an error | Now: `market_rehearsal`. Next: the DataVault dbt slice, the narrow-search trigger (CORRECTION 54). See [`DBT_GUIDE.md`](DBT_GUIDE.md) |
| `docker-compose.yaml` for local Airflow | Docker Compose | Stage 2 orchestration (Airflow DAGs themselves are Python) |
| Kubernetes manifests, Helm `values.yaml` | kubectl / Helm | Stage 2 (Docker & Kubernetes) |
| Pipeline config your own code reads | `yaml.safe_load` + Pydantic | AFC ticker lists, plan-rule tables, eval configs |

**What this buys you in an interview:** a hiring manager reading a DataVault PR
will see `schema.yml` tests, a CI workflow and a Compose file before any Python.
Clean, linted, validated YAML is the first production signal in the repo.

---

## 3. One-time setup

```bash
# Library — only in the project or member that reads YAML at runtime
uv add pyyaml                                   # single repo
uv add --package <member> pyyaml                # workspace member
uv add --dev types-PyYAML                       # stubs, so mypy can type-check `import yaml`

# Linter — an application, not a library (UV_GUIDE §1: libraries vs applications)
uv tool install yamllint

# Round-trip editing (keeps comments) — only if code must rewrite a YAML file
uv add ruamel.yaml
```

**Editor.**
- **VS Code:** install the Red Hat *YAML* extension (`redhat.vscode-yaml`). It
  validates GitHub workflows and Compose files against their published JSON
  Schemas as you type.
  - **Disable it in repos with a dbt project.** It flags valid dbt keys such as
    `static_analysis` as errors, and dbt recommends disabling it while you use
    the dbt extension. Use *Disable (Workspace)* so it stays on in your other
    repos. The dbt extension validates dbt YAML, and `check-yaml` / `yamllint`
    still cover the workflow files in that repo
    ([`DBT_GUIDE.md` §3](DBT_GUIDE.md#3-one-time-machine-setup)).
  - **Its formatter wraps long flow mappings** (`- { a: 1, b: 2, … }`) over
    several lines, and `yamllint` rejects that layout
    ([§11](#wrong-indentation-expected-12-but-found-14-in-a-flow-mapping)).
    Write long rows as block mappings instead.
- **nano:** add these lines to `~/.nanorc` so Tab inserts spaces and new lines
  keep their indent:
  ```
  set tabstospaces
  set tabsize 2
  set autoindent
  ```
  Save with `Ctrl+O` → `Enter`, exit with `Ctrl+X`.

---

## 4. Syntax — the building blocks

```yaml
# Comments start with #
name: john            # mapping: key: value (space after the colon is required)
age: 24               # int
active: true          # bool — write exactly true / false
manager: ~            # null (an empty value is also null)

skills:               # block sequence
  - python
  - sql
tags: [etl, dbt]      # flow sequence — same thing on one line
address: {city: Greenville, state: SC}   # flow mapping
```

### Multi-line strings

```yaml
literal: |            # keeps line breaks
  line one
  line two
folded: >             # joins lines with spaces
  line one
  line two
stripped: |-          # `-` drops the final newline
  no trailing newline
```

Loaded result:

```python
{
    "literal": "line one\nline two\n",
    "folded": "line one line two\n",
    "stripped": "no trailing newline",
}
```

Use `|` for SQL, shell scripts and the `run:` steps in GitHub Actions. Use `>`
for long prose descriptions.

### Documents

`---` starts a new document. A single file can hold several documents, which is
common in Kubernetes manifests:

```yaml
---
name: a
---
name: b
```

`yaml.safe_load` refuses a file with two documents. Use `yaml.safe_load_all`
instead ([§6](#6-yaml--python--json)).

---

## 5. Lists of dictionaries — the dash rule

This is the shape you will see most: a list of records.

```yaml
- name: apple      # "- " starts a new list item; a dict starts right after it
  color: red       # aligned under "name" → same dict
  weight: 100g
- name: orange     # new "- " → new list item → new dict
  color: orange
  weight: 90g
```

**The dash counts as indentation.** The `- ` pushes `name` two columns to the
right. `color` and `weight` are indented two spaces so they line up under
`name`, which is what tells YAML they belong to the same dict. You don't see a
separate indent level because the dash already provides it.

This spelled-out form means exactly the same thing:

```yaml
-
  name: apple
  color: red
  weight: 100g
```

In Python:

```python
[
    {"name": "apple", "color": "red", "weight": "100g"},
    {"name": "orange", "color": "orange", "weight": "90g"},
]
```

### Exercise — dictionary → array

Convert the dictionary `employee` into an array `employees`:

```yaml
# Before — one dictionary
employee:
  name: john
  gender: male
  age: 24
```

```yaml
# After — a list of dictionaries
employees:
  - name: john
    gender: male
    age: 24
  - name: sarah          # add records with a new "- "
    gender: female
    age: 28
```

Three changes:
1. Pluralize the key.
2. Add `- ` before the first key.
3. Indent the other keys to line up after the dash.

In Python, it's **a dict whose value is a list of dicts**:

```python
{
    "employees": [
        {"name": "john", "gender": "male", "age": 24},
        {"name": "sarah", "gender": "female", "age": 28},
    ]
}
```

JSON APIs return the same shape, and it loads directly into a table:
`pd.DataFrame(data["employees"])` gives one row per employee.

---

## 6. YAML ↔ Python ↔ JSON

### Read

```python
from __future__ import annotations

import json
from pathlib import Path

import yaml

with Path("employees.yaml").open(encoding="utf-8") as f:
    data = yaml.safe_load(f)  # never yaml.load — see §7

print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
```

| `json.dumps` flag | Why |
|---|---|
| `indent=2` | Pretty-prints. `{}` = dict, `[]` = list |
| `ensure_ascii=False` | Prints `José`, not `José` |
| `default=str` | YAML turns `2026-10-30` into a `date`, and JSON can't serialize dates |
| `sort_keys=True` | Optional — alphabetical keys, handy when comparing two files |

Without `default=str`, an unquoted date fails:

```
TypeError: Object of type date is not JSON serializable
```

The pretty-printer is a debugging tool. In `src/` the rule is structlog, not
`print()` — log the *shape* (`log.info("config_loaded", keys=list(data))`), never
the payload.

### Several documents in one file

```python
docs = list(yaml.safe_load_all(f))  # [{'name': 'a'}, {'name': 'b'}]
```

### Write

```python
yaml.safe_dump(data)  # default
yaml.safe_dump(data, sort_keys=False, allow_unicode=True)  # what you want
```

```yaml
# default — keys re-sorted, accents escaped
employees:
- age: 24
  name: "Jos\xE9"

# sort_keys=False, allow_unicode=True — your order, readable text
employees:
- name: José
  age: 24
```

Two things PyYAML's dumper always does:

- **It drops every comment.** If code must edit a hand-written YAML file and
  keep its comments, use ruamel.yaml's round-trip mode:
  ```python
  from ruamel.yaml import YAML

  y = YAML()  # round-trip is the default
  y.indent(mapping=2, sequence=4, offset=2)  # dash indented, lints clean
  doc = y.load(path)
  doc["employees"][0]["age"] = 25
  y.dump(doc, path)  # comments and order preserved
  ```
- **It writes list dashes at column 0** under their key. That's valid YAML, but
  it fails yamllint's default `indentation` rule
  ([§11](#wrong-indentation-expected-at-least-1-on-a-file-your-code-wrote)).

---

## 7. Type traps — when YAML guesses wrong

PyYAML follows **YAML 1.1** rules, from 2005. ruamel.yaml follows **YAML 1.2**,
which fixed several of them. Same file, run through both:

| You wrote | PyYAML `safe_load` (1.1) | ruamel `typ="safe"` (1.2) | Fix |
|---|---|---|---|
| `country: NO` | `False` | `'NO'` | `"NO"` |
| `switch: on` / `answer: yes` | `True` | `'on'` / `'yes'` | `"on"` |
| `zip: 01234` | `668` (octal!) | `1234` | `"01234"` |
| `python: 3.10` | `3.1` | `3.1` | `"3.10"` |
| `created: 2026-10-30` | `date(2026, 10, 30)` | `date(…)` | `"2026-10-30"` if you need a string |
| `manager:` (empty) or `~` | `None` | `None` | `""` for an empty string |
| `weight: 100g` | `'100g'` | `'100g'` | already a string |

The country-code case is known as **"the Norway problem"**.

### It's already in this repo

`ci.yml` starts with `on:`. Loaded with PyYAML:

```python
>>> list(yaml.safe_load(open(".github/workflows/ci.yml")))
['name', True, 'permissions', 'concurrency', 'jobs']
```

The key `on` became the boolean `True`. GitHub's own parser reads it correctly,
so CI is fine, but any Python tool you write that reads a workflow must look up
`data[True]`, not `data["on"]`. This is why yamllint's `truthy` rule has a
`check-keys` option ([§10](#10-linting--check-yaml-vs-yamllint)).

### The domain version of this bug

Retirement-plan and trading config is full of values that *look* numeric but
are really codes:

| Value | Unquoted result | Why it hurts |
|---|---|---|
| Plan number `001` | `1` | Breaks the join to the three-digit plan ID |
| 1099-R distribution code `7` next to `G` | `7` (int) and `'G'` (str) | Mixed types in one column; pandas makes it `object`, equality checks fail |
| Ticker `ON`, `NO`, `Y` | `True` / `False` | A real ticker turns into a boolean |
| `version: 1.10` | `1.1` | Silently pins the wrong release |

**Rule:** quote every ID, code, ticker, version, ZIP, plan number and account
suffix. Then validate with Pydantic ([§9](#9-validating-with-pydantic)), so a
missing quote fails loudly instead of loading as the wrong type.

### Duplicate keys — the silent overwrite

```yaml
name: a
name: b
```

PyYAML returns `{'name': 'b'}` with no warning: the last key wins.
`check-yaml` and `yamllint` both reject it ([§10](#10-linting--check-yaml-vs-yamllint)).

### Jinja inside YAML (dbt)

dbt reads `{{ … }}` and `>=` as its own syntax, but YAML parses the file
first. Unquoted, both break the parse:

| You wrote | YAML sees | Fix |
|---|---|---|
| `+static_analysis: {{ env_var('X', 'baseline') }}` | a flow mapping `{ … }` → `ParserError` | `"{{ env_var('X', 'baseline') }}"` |
| `require-dbt-version: >=2.0.0,<3.0.0` | a folded block scalar `>` → `ScannerError` | `">=2.0.0,<3.0.0"` |

**Rule:** quote every Jinja expression and every version range. The exact
errors are in [§11](#parsererror-expected--or--but-got-scalar).

### Never `yaml.load`

`yaml.load()` on untrusted input could run arbitrary code (CVE-2017-18342,
CVSS 9.8). Since PyYAML 6.0 it refuses to run without an explicit `Loader`:

```
TypeError: load() missing 1 required positional argument: 'Loader'
```

`FullLoader` was also exploitable before 5.4 (CVE-2020-14343). **Use
`yaml.safe_load`, always.** It builds only plain dicts, lists and scalars.

---

## 8. Anchors, aliases and merge keys

Write a block once and reuse it, instead of copy-pasting:

```yaml
x-defaults: &defaults        # &name = anchor ("remember this")
  restart: unless-stopped
  env_file: .env

services:
  api:
    <<: *defaults            # *name = alias; << = merge its keys in here
    image: example/api
  worker:
    <<: *defaults
    image: example/worker
    restart: "no"            # a local key overrides the merged one
```

Result:

```json
{
  "api":    {"restart": "unless-stopped", "env_file": ".env", "image": "example/api"},
  "worker": {"restart": "no",             "env_file": ".env", "image": "example/worker"}
}
```

Note the quoted `"no"` on the last line: unquoted, it would load as `False`
([§7](#7-type-traps--when-yaml-guesses-wrong)).

Rules:
- **Compose ignores every top-level key that starts with `x-`.** That makes
  `x-*` the standard place to park anchors.
- **`<<` merges mappings only.** It can't merge sequences.
- **`<<` is a YAML 1.1 extension.** Compose, PyYAML and ruamel support it; not
  every consumer does. Test before relying on it in a new tool.
- **Anchors stay in one file.** Reuse across files is a job for Compose
  `include:`/`extends:` or dbt macros, not YAML.

---

## 9. Validating with Pydantic

`yaml.safe_load` tells you the file *parsed*. It does not tell you the file is
*right*. Production standard (AGENTS.md): **all external data goes through
Pydantic**, and a config file is external data.

```python
from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field


class Employee(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    gender: Literal["male", "female"]
    age: int = Field(ge=18, le=100)


class Roster(BaseModel):
    model_config = ConfigDict(extra="forbid")

    employees: list[Employee]


def load_roster(path: Path) -> Roster:
    """Load and validate an employee roster.

    Parameters
    ----------
    path : Path
        YAML file with a top-level ``employees`` list.

    Returns
    -------
    Roster
        Validated, immutable records.

    Raises
    ------
    pydantic.ValidationError
        If any record is missing a field, has an extra field or a wrong type.
    """
    with path.open(encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    return Roster.model_validate(raw)
```

Give it `age: "twenty"` and it fails at load time, naming the exact record:

```
1 validation error for Roster
employees.1.age
  Input should be a valid integer, unable to parse string as an integer
  [type=int_parsing, input_value='twenty', input_type=str]
```

What each setting buys you:

| Setting | Catches |
|---|---|
| `extra="forbid"` | Typos such as `agee: 24`, which would otherwise be silently ignored |
| `Literal[...]` | Values outside an allowed set, such as distribution codes or environments |
| `Field(ge=…, le=…)` | Out-of-range numbers |
| `frozen=True` | Config mutated after load |
| `str` on a code field | An unquoted `7` arriving as `int` — Pydantic v2 refuses int → str by default (`Input should be a valid string`) |

**Where secrets go:** never in YAML. Credentials stay in `.env`, read only by
`src/config/settings.py` as `SecretStr`. pydantic-settings *can* read a YAML file
(`YamlConfigSettingsSource`, installed via the `pydantic-settings[yaml]` extra),
but keep that for non-secret, versioned config. The environment remains the only
source of credentials.

---

## 10. Linting — `check-yaml` vs `yamllint`

The standard config already runs `check-yaml`. Here is what each tool catches,
run against the same broken files:

| Problem | `check-yaml` (ruamel) | `yamllint` |
|---|---|---|
| Tab in indentation | ✅ fails | ✅ fails |
| Bad indentation / syntax | ✅ fails | ✅ fails |
| Duplicate keys | ✅ fails | ✅ fails (`key-duplicates`) |
| Two documents in one file | ✅ fails (unless `--allow-multiple-documents`) | ✅ allowed by design |
| `NO` / `on` / `yes` as values | ❌ passes | ✅ `truthy` |
| `01234` implicit octal | ❌ passes | ✅ `octal-values` (opt-in) |
| `3.10` → `3.1` | ❌ passes | ❌ passes — quoting discipline + Pydantic |
| Line length, trailing spaces, consistent indent | ❌ | ✅ |

**`check-yaml` answers "does it parse?" `yamllint` answers "does it mean what I
think it means?"**

### Proposed `.yamllint` (not yet in the repo — needs approval)

```yaml
extends: default
# Generated, installed or archived YAML isn't yours to lint: the course
# archive, the published docs site, dbt build output, installed dbt packages
# and the lockfile `dbt deps` writes. Patterns only; no comments inside the block.
ignore: |
  courses/
  docs/dbt-docs/
  **/target/
  **/dbt_packages/
  **/dbt_internal_packages/
  **/package-lock.yml
rules:
  document-start: disable        # no mandatory leading "---"
  line-length:
    max: 120                     # long hook/action pins and comments
  truthy:
    allowed-values: ["true", "false"]
    check-keys: false            # GitHub Actions' `on:` key is intentional
  comments:
    min-spaces-from-content: 1   # matches `rev: <sha>  # frozen: vX` style
  braces:
    max-spaces-inside: 1         # allows `{ count: 24, period: hour }`
  octal-values:
    forbid-implicit-octal: true  # 01234 must be quoted
```

**Checked against this repo (1 Dec 2026):**

- `ci.yml`, `.pre-commit-config.yaml` and `ISSUE_TEMPLATE/config.yml` pass
  with **0 findings**. Under yamllint's bare defaults, the same three files
  produce 26 line-length errors and one `truthy` warning on `on:`, which is
  why the config above is tuned rather than default.
- **Why each `ignore:` line exists.** `package-lock.yml` is written by
  `dbt deps` with list dashes at column 0, the same layout as PyYAML's dumper
  ([§11](#wrong-indentation-expected-at-least-1-on-a-file-your-code-wrote)).
  The course archive fails `new-line-at-end-of-file`, and `end-of-file-fixer`
  already skips `courses/`, so the linter skips it too.
- **Why `braces` allows one space.** Without it, every `{ count: 24 }` in the
  dbt files is an error.
- **14 findings remain in the dbt YAML, all fixable by hand:**
  - 12 `indentation` errors in
    `foundations/dbt/market_rehearsal/models/marts/market/_market__models.yml`
    lines 136–149. The unit-test rows there were wrapped as multi-line flow
    mappings; rewrite them as block mappings
    ([§11](#wrong-indentation-expected-12-but-found-14-in-a-flow-mapping)).
  - 2 `comments-indentation` warnings: `_int_market__models.yml:53` and
    `_market__models.yml:86`. Align each comment with the line below it.

  `--strict` fails on warnings too, so fix all 14 before adding the hook.

### Proposed hook (Tier A, after `check-yaml`)

```yaml
  - repo: https://github.com/adrienverge/yamllint
    rev: <sha>  # frozen: v1.38.0 — resolve with `pre-commit autoupdate --freeze`
    hooks:
      - id: yamllint
        args: [--strict]           # warnings fail too — matches "CI is the wall"
```

Same rule as every other hook: config lives in `.yamllint`, never in `args:`.

Run it once by hand before wiring it in:

```bash
yamllint .
```

In GitHub Actions it detects the runner and switches to annotation output on its
own.

---

## 11. Troubleshooting — every error we reproduced

### `found character '\t' that cannot start any token`

```
ScannerError: while scanning for the next token
found character '\t' that cannot start any token
  in "tab.yaml", line 2, column 1
```

A Tab key press. Replace it with spaces, and set `tabstospaces` in nano
([§3](#3-one-time-setup)). In VS Code, check the status bar says **Spaces: 2**.

### `expected <block end>, but found '<block mapping start>'`

```
ParserError: while parsing a block collection
  in "badindent.yaml", line 2, column 3
expected <block end>, but found '<block mapping start>'
  in "badindent.yaml", line 3, column 4
```

Keys inside one list item don't line up. Every key after `- name:` must start
in the same column as `name`. Count the columns. The second line number points
at the misaligned key.

### `expected a single document in the stream`

```
ComposerError: expected a single document in the stream
```

The file has more than one `---`. Use `yaml.safe_load_all`, or remove the extra
separator. For `check-yaml`, add `args: [--allow-multiple-documents]` on that
hook.

### `Object of type date is not JSON serializable`

An unquoted `2026-10-30` loaded as a `date`. Use `json.dumps(..., default=str)`,
or quote the value if it should be a string.

### `load() missing 1 required positional argument: 'Loader'`

The code calls `yaml.load(...)`. Replace it with `yaml.safe_load(...)`
([§7](#never-yamlload)).

### `KeyError: 'on'` when reading a workflow

PyYAML loaded the key as `True` ([§7](#its-already-in-this-repo)). Look up
`data[True]`, or load with ruamel.yaml (YAML 1.2), which keeps `'on'`.

### A value changed silently (`01234` → `668`, `3.10` → `3.1`, `NO` → `False`)

YAML guessed the type ([§7](#7-type-traps--when-yaml-guesses-wrong)). Quote the
value. Then add a Pydantic model so the next unquoted value fails at load time
instead of in production.

### A key's value is "wrong" but nothing errored

Look for a duplicate key further down: PyYAML keeps the last one. Run
`yamllint file.yaml`, and it will name the line.

### `wrong indentation: expected at least 1` on a file your code wrote

PyYAML's `safe_dump` writes list dashes at column 0, and so does `dbt deps`
when it writes `package-lock.yml`. Either dump with ruamel.yaml using
`y.indent(mapping=2, sequence=4, offset=2)`, or exclude generated files from
yamllint (the `ignore:` block in [§10](#10-linting--check-yaml-vs-yamllint)).

### `ParserError: expected ',' or '}', but got '<scalar>'`

```
yaml.parser.ParserError: while parsing a flow mapping
  in "dbt_project.yml", line 3, column 24
expected ',' or '}', but got '<scalar>'
```

An unquoted `{{ env_var(...) }}` in a dbt file: to YAML, `{` opens a flow
mapping. Quote the whole expression
([§7](#jinja-inside-yaml-dbt)).

### `ScannerError: expected chomping or indentation indicators`

```
yaml.scanner.ScannerError: while scanning a block scalar
expected chomping or indentation indicators, but found '='
```

An unquoted `require-dbt-version: >=2.0.0,<3.0.0`: `>` starts a folded block
scalar. Quote the range ([§7](#jinja-inside-yaml-dbt)).

### `wrong indentation: expected 12 but found 14` in a flow mapping

A long flow-mapping row was wrapped over several lines (the Red Hat
formatter's layout):

```yaml
- {
    ticker: ALFA,
    session_date: "2026-01-05",
  }
```

It parses, but `yamllint` checks the wrapped lines against block indentation.
The numbers in the message depend on how deep the row sits: 12/14 in
`_market__models.yml`, 4/6 for the snippet above.
Keep short rows on one line (`- { ticker: ALFA, session_date: "2026-01-05" }`)
and write long ones as block mappings:

```yaml
- ticker: ALFA
  session_date: "2026-01-05"
  session_open_at: "2026-01-05 09:30:00"
```

### `json.dumps` shows `"true": "push"`

Same `on:` trap: the key was the boolean `True`, and JSON can only write it as
the string `"true"`.

---

## 12. Quick reference

| Goal | Command / syntax |
|---|---|
| Edit in terminal | `nano file.yaml` · `code file.yaml` |
| Dict entry | `key: value` |
| List item | `- item` |
| List of dicts | `- name: x` then aligned `  other: y` |
| Inline list / dict | `[a, b]` · `{k: v}` |
| Null | `~` or empty value |
| Keep line breaks / fold lines | `\|` · `>` (`\|-` drops final newline) |
| New document | `---` |
| Force a string | `"NO"` · `"01234"` · `"3.10"` |
| Jinja or a version range in dbt YAML | `"{{ env_var('X', 'default') }}"` · `">=2.0.0,<3.0.0"` |
| Reuse a block | `&anchor` … `<<: *anchor` |
| Load one doc | `yaml.safe_load(f)` |
| Load many docs | `list(yaml.safe_load_all(f))` |
| Pretty-print | `json.dumps(data, indent=2, ensure_ascii=False, default=str)` |
| Write YAML | `yaml.safe_dump(data, sort_keys=False, allow_unicode=True)` |
| Edit and keep comments | `ruamel.yaml.YAML()` round-trip |
| Validate | `Model.model_validate(yaml.safe_load(f))` |
| To a DataFrame | `pd.DataFrame(data["employees"])` |
| Does it parse? | `pre-commit run check-yaml --all-files` |
| Does it mean what I think? | `yamllint .` |

---

## 13. Production rules

1. **`yaml.safe_load`, never `yaml.load`.** No exceptions, including in
   notebooks.
2. **Spaces only, two per level.** Configure the editor once and never fight
   Tab again.
3. **Quote every code, ID, ticker, version, ZIP and plan number.** If a value is
   a label, it's a string. The same goes for every Jinja expression and version
   range in dbt YAML.
4. **Validate every YAML file your code reads with Pydantic, using
   `extra="forbid"`.** A file that parses is not a file that's correct.
5. **No secrets in YAML.** Credentials live in `.env` → `settings` → `SecretStr`.
   YAML is committed; `.env` never is.
6. **No real data in YAML fixtures.** Same synthetic-only rule as `data/`. The
   PII guard applies to config files too.
7. **`check-yaml` for syntax, `yamllint` for meaning.** Config lives in
   `.yamllint`, not in hook `args:`.
8. **Never hand-edit generated YAML.** Regenerate it, the same rule as
   `.claude/agents/` and the Mermaid C4 export.
9. **Round-trip edits go through ruamel.yaml.** PyYAML deletes every comment it
   touches.
10. **Anchors over copy-paste, but only within one file.** Park them under `x-*`
    in Compose files.

---

## 14. Sources

- PyYAML loader security — [CVE-2017-18342 (Red Hat)](https://access.redhat.com/security/cve/CVE-2017-18342) ·
  [CVE-2020-14343 (AttackerKB)](https://attackerkb.com/topics/cve-2020-14343)
- YAML 1.1 vs 1.2 type traps — [YAML parsing traps: the Norway problem](https://toolbox-site-for-google-adsense.pages.dev/blog/yaml-parsing-traps-norway-problem)
- ruamel.yaml round-trip and YAML 1.2 — [ruamel.yaml overview](https://yaml.dev/doc/ruamel.yaml/overview)
- yamllint rules and pre-commit integration — [yamllint docs](https://yamllint.readthedocs.io/en/stable/) ·
  [rules](https://yamllint.readthedocs.io/en/stable/rules.html) ·
  [integration](https://yamllint.readthedocs.io/en/stable/integration.html)
- Compose `x-` extension fields and merge keys — [Docker Docs: Extensions](https://docs.docker.com/reference/compose-file/extension/)
- pydantic-settings YAML source — [pydantic-settings API](https://pydantic.dev/docs/validation/latest/api/pydantic_settings/)
