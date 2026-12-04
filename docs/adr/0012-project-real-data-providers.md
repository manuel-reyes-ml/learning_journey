# ADR-0012 — Project code sends real data to the Claude API or Azure OpenAI only; every other provider gets synthetic data

- **Status:** Accepted (2026-12-02)
- **Date:** 2026-12-02
- **Deciders:** Manuel Reyes
- **Supersedes:** the local-model routing in `ai-sdk-patterns.mdc` (core principle 1, the
  provider-abstraction rules and checklist) and in `testing-and-eval.mdc` (judge routing)
- **Related:** ADR-0010 (the agents' rule — unchanged) · roadmap CORRECTION 68

## Context

ADR-0010 split data access by model family for the **agent harnesses**: Claude models may
read real data, read-only, with Daybright's approval; the OpenCode Go models get code and
synthetic data only. It left the **projects' own run-time routing** where it was: finance
and proprietary data to a local Ollama model, a local judge for proprietary eval data, and
"the fallback is local, never cloud".

That routing rested on the same local models CORRECTION 67 stopped using. Qwen3.5 9B
fabricated findings five runs out of five (ADR-0008) and was too slow to use. A routing
rule whose default target is gone sends real data nowhere at best, and to whatever the
fallback finds at worst.

Manuel stated the run-time rule on 2 December 2026: real and synthetic data may go to the
**Claude API** or **Azure OpenAI**; other models — Gemini, the OpenCode Go models — get
synthetic data only. The agents' rule (ADR-0010) stays as it is.

Two facts about the providers shape the conditions:

- Both exclude training. Azure OpenAI prompts and completions are not used to train,
  retrain or improve the base models, and are not available to OpenAI.
- Azure OpenAI runs abuse monitoring: flagged prompts and completions can be stored and
  reviewed by people unless Microsoft approves a customer's request for modified abuse
  monitoring. Microsoft's page no longer states a retention window.

## Decision

**Two providers are cleared for real data in project code; everything else is synthetic-only.**

1. **Real data goes only to the Claude API or Azure OpenAI** (Microsoft Foundry). Synthetic
   data may go there too.
2. **Every other provider gets synthetic or public data only** — Gemini, OpenRouter
   (DeepSeek / MiniMax), the OpenCode Go models, any local model. Free or training-eligible
   tiers never touch project data.
3. **The boundary is a setting, checked at startup.** `Settings.data_class:
   Literal["real", "synthetic"]` defaults to `"real"`, so the safe value needs no
   configuration. `REAL_DATA_PROVIDERS = {"anthropic", "azure_openai"}`; a model validator
   raises if `data_class == "real"` and the provider or the eval judge is outside it.
   `AIProvider` re-checks an explicit provider override.
4. **Real data fails closed.** It may fall back from one cleared provider to the other,
   never further. If neither answers after `stamina`'s capped retries, the run stops.
5. **Eval judges follow the data.** Real or proprietary eval data is judged by the Claude
   API or Azure OpenAI — the one that did not generate, so Claude generates and Azure
   OpenAI judges, which also satisfies "judge ≠ generator". Public synthetic repos keep
   the judge their scope records (AFC §6.7: Gemini, paid tier). Real-data evals never run
   in CI.
6. **Before the first real-data run on each provider,** record its retention terms: on
   Azure OpenAI, whether modified abuse monitoring is approved for the subscription.

## Alternatives considered

**Keep local routing as the default with a smaller local model.** Rejected: the evidence
that retired the local planner (ADR-0008) applies to any model on the same hardware, and a
default that cannot do the work is not a privacy control.

**Claude API only, as for the agents.** Rejected by Manuel's ruling: Azure OpenAI is
already a named PostCheck substrate, sits under enterprise terms that exclude training, and
gives real-data evals a judge from a different provider than the Claude generator.

**Allow any provider whose retention is 0 days.** Rejected: terms can change while a model
keeps being served (GLM-5.2 left the Go privacy table in December 2026), and no approval
covers those providers for real data.

## Consequences

**Positive.** One rule per layer, each stated once. The safe configuration is the default,
a misconfiguration fails before any data moves, and real-data evals get a judge that is not
the generator's provider.

**Negative — accepted.**
- The $0 local judge is gone: judge calls cost money. Mitigation: cache judge calls by
  content hash, run a stratified subset per PR and the full set nightly.
- Azure OpenAI's abuse monitoring is a retention and human-review path until modified
  abuse monitoring is approved.
- Two cleared providers means two sets of terms to recheck when either changes.

**Not decided here (owed to each project's scope).** PostCheck's third named substrate is
local Ollama on synthetic data — a portability demonstration, not a privacy route (C33 §9).
The PolicyPulse substrate benchmark on AMD credits likewise. Both are allowed by this rule;
whether to keep them is a scope decision.

**Propagation.** `AGENTS.md`, `CLAUDE.md`, `ai-sdk-patterns.mdc`, `testing-and-eval.mdc`
(adds an Azure OpenAI judge), `observability.mdc` (the `Settings` example),
`project-scaffold.mdc`, `learning-mode.mdc`, `streamlit-patterns.mdc`; the `eval-guardian`,
`security-auditor` and `pattern-scout` prompts; the `/eval` and `/draft-issue` bodies; the
Issue, PR, task-brief, README and model-card templates and the flagship checklist; the
repository README; banners on the local-model setup guides. Not done here: the project
scope documents.

## Verification

- `Settings(data_class="real", ai_provider="gemini")` raises; `ai_provider="azure_openai"`
  does not; `Settings(data_class="synthetic", ai_provider="gemini")` does not.
- `Settings(data_class="real", eval_judge_provider="gemini")` raises.
- With `data_class="real"`, both cleared providers failing every attempt: the run exits
  non-zero after the `stamina` budget and no request reaches a third provider (assert on the
  recorded calls).

## Falsifier

Revisit if Daybright's approval changes scope, if either provider's data terms change, or if
a real value is found in any other provider's request, log or trace.
