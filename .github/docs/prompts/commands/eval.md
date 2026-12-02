Report the AI evaluation suite results and quality scores.

All context you need has already been injected above this text by
`.github/scripts/eval_context.sh`.

**Do not attempt to load any of it yourself.** This body contains no `!` blocks and no
`@` references by design: command-template substitution is single-pass, so either would
arrive as literal text and silently never run (ADR-0003, `command-context-loading`).

**Check the context first.** If a block above is missing, empty, or shows a line
beginning `CONTEXT_ERROR`, **STOP and report which one**. Do not infer, reconstruct, or
reason from the rules files in place of the missing output.

**This command emits a PASS/FAIL verdict on an eval gate.** A fabricated PASS
propagates into README claims and the flagship checklist. If the `DEEPEVAL RUN` block
is absent, empty, or errored, **STOP and report FAIL — no verdict possible**. Never
infer scores from the thresholds listed below; those are targets, not results.

Report every metric the suite emits as `score vs threshold` with PASS/FAIL, grouped by
family. Metric definitions are in the `EVAL SUITE SOURCE` block — report only the
families this project actually uses.

**RAG / generation (all AI projects):**
- Answer Relevancy    target > 0.80
- Faithfulness        target > 0.85   (> 0.90 for AFC / Crucible — finance sensitivity)
- Hallucination       target: violation **rate** < 0.15   (< 0.10 for AFC / Crucible)

> ⚠️ **Read the direction before judging Hallucination.** From DeepEval 4.3,
> `HallucinationMetric` scores *consistency* (1 = no contradiction), and `threshold` is a
> **minimum**. On first use the run prints a DeprecationWarning that the metric "now
> scores in the same direction as every other deepeval metric". If that warning (or a
> deepeval ≥ 4.3 version line) is in the `DEEPEVAL RUN` block: rate = 1 − score, and the
> suite threshold must be ≥ 0.85 (≥ 0.90 for AFC / Crucible). A suite still passing
> `threshold=0.15` on the new direction is **not a gate**. Report it as **FAIL —
> misconfigured gate**, whatever its score. If the direction can't be determined from the
> blocks, say so; don't guess.

**Agentic (AFC, Crucible — suite must supply `tools_called` / `expected_tools`):**
- Tool Correctness    target = 1.00   deterministic — every expected tool called, right selection + args
- Task Completion     target > 0.80   LLM-judged — agent resolved the multi-step goal

**Custom criteria — GEval (FormSense schema adherence, domain rules):**
- `GEval:<criterion>` target >= 0.85   (or the project's stated threshold)

**Classification gates (PostCheck — blocking per its scope §9):**
- False-NIGO rate (precision on NIGO) · False-CRITICAL rate · False-CRITICAL **lower than**
  the flattened baseline · report-format conformance · per-substrate parity
  (Anthropic · Azure OpenAI · Ollama). NIGO recall and field-level F1: report, not blocking.

Rules:
- For any metric below threshold, name the specific failing test case and its score.
- Report the judge model the suite configures, read from the `EVAL SUITE SOURCE` block.
  Flag it if the suite builds no judge explicitly, which means DeepEval's default is in
  use, or if it sets `DEEPEVAL_MODEL` (DeepEval doesn't read that variable).
- Judge policy: proprietary or real data is judged only by the **Claude API** or **Azure
  OpenAI** (CORRECTION 68). In a public, synthetic-only repo, follow the project's recorded
  policy (AFC scope §6.7 records a Gemini judge). Flag any other judge on non-synthetic
  data, and flag a **judge from the same provider as the generator** unless a cross-judge
  agreement (κ) is reported.
- Tool Correctness is deterministic (no judge); Task Completion & GEval use the LLM judge.
- A Claude judge built with `temperature=` documents a control that no longer exists (API
  2026-10-21 removed sampling parameters; DeepEval drops it for current Claude models).
  Note it; judge reproducibility comes from the response cache and the recorded exact
  model id, not from temperature.
- Say where the results are saved. Scratch output in `logs/evaluation/` is fine; a score
  quoted in a README must come from `runs/<run_id>/` beside its manifest — flag it if not.
- Report the labeled-set size; flag it if under 30 cases (or under the scope's own floor —
  AFC ≥ 60 bases, PostCheck 200) or missing adversarial / PII-probing inputs.
- The `CI EVAL GATE WIRED?` block tells you whether this is a gate or an assertion.
  Report `NO CI EVAL JOB FOUND` as blocking. A CI job that cannot reach its judge (no judge
  key in the CI secrets) is not a gate either, and a CI job that evaluates real data is a
  🔴 finding. Say so.
- Active portfolio is four flagships — DataVault, PolicyPulse, Crucible, PostCheck — plus
  FormSense and AFC (supporting). **ODI and StreamSmart are backlog** — note them as
  outside the active set, not as portfolio gates.
- **On any Crucible run, state explicitly:** eval scores never authorize a live trade.
  The live path is gated by mandatory human sign-off plus a kill-switch, independent of
  any metric.
- Conclude with **PASS** (all thresholds met) or **FAIL** (list failing metrics).
- Do **NOT** modify any files — report only.
