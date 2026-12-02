Generate a PR description for the current branch.

All context you need has already been injected above this text by
`.github/scripts/pr_prep_context.sh`.

**Do not attempt to load any of it yourself.** This body contains no `!` blocks and no
`@` references by design: command-template substitution is single-pass, so either would
arrive as literal text and silently never run (ADR-0003, `command-context-loading`).

**Check the context first.** If a block above is missing, empty, or shows a line
beginning `CONTEXT_ERROR`, **STOP and report which one**. Do not infer, reconstruct, or
reason from the rules files in place of the missing output.

The `PR TEMPLATE` block defines the structure; follow it **exactly**, in its section
order. The `APPROVED LABELS` block is the only permitted label source.

- **What and why** — first sentence says what the PR does, in the imperative; then the
  problem and the context a future reader needs. **How:** 2–4 bullets by area, from the
  `CHANGE SUMMARY` block. **Not in this PR:** what a reviewer might expect but is left out.
  The link line carries `Closes #XX` from the `COMMIT FOOTERS` block (if it reports no
  footer, leave `<TODO: link Issue>` and flag it) and the task brief path.
- **Type of change** — tick one; tick **Breaking change** only with what breaks and the
  migration. **Packs touched** must match the linked Issue and the task brief: cross-check
  against the `TASK BRIEF FOR THIS BRANCH` block and flag any mismatch rather than
  guessing. Expand and fill only the ticked packs; delete the rest.
- **Acceptance criteria** — observable outcomes mirrored from the Issue; tick none you
  can't show.
- **How it was tested** — the uv-native commands from the template, with pasted results.
  The lock check is `uv sync --locked` (or `uv lock --check`). If the `PR TEMPLATE` block
  shows `uv sync --frozen` with "fails if uv.lock is stale", write `--locked` and flag the
  template line: `--frozen` never checks staleness (CORRECTION 65). For a change that
  produces a published number, name the `runs/<run_id>/` it came from (leave
  `<TODO: run_id>` if the diff shows none).
- **Impact and risk** — user/downstream-facing change (or `NONE`), dependency changes,
  risk and rollback, edge cases, anything to do before or after merge.
- **Decisions and docs** — ADR added where an alternative was rejected (or say why none
  was needed) · `architecture.dsl` and `make diagrams` if boundaries changed · README
  sections still accurate. Read the `ADR / ARCHITECTURE CHANGES` block; if it is empty and
  the diff contains a real rejected alternative, say so.
- **AI assistance** — the tools, agents and models from the task brief and the branch;
  what they drafted versus what was written by hand. Leave the review box unticked: only
  the human can tick it.
- **Reviewer notes** — the 2–3 places most likely to be wrong.
- **Merge checklist** — copy it as is, unticked; the human ticks it.

Also provide:
- A PR title in conventional-commits form: `type(scope): description`, imperative,
  lowercase, <= 72 chars, stating the outcome
- Suggested labels from the `APPROVED LABELS` block only — one sentence each on why
- One paragraph for the GitHub "extended description" / merge body

Rules:
- Do not invent validation results — leave `<TODO: paste output>` where a command
  hasn't run. This command loads no test output by design; `/review` and `/test` are
  where results come from.
- Keep production figures out of the description: the deposition test applies to PR
  text too.

Output everything as one Markdown block I can paste into GitHub.
Do **NOT** create the PR — I create it manually.
