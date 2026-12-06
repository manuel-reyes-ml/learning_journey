# 🏆 LLM Benchmark Comparison — December 2026 (v5.0)

> **Version:** 5.0 (December 5, 2026)
> **Supersedes:** `llm-benchmark-comparison--november-2026-v4_0.md` (November 18, 2026)
>
> 📝 **Changelog v5.0:** **Narrowed to the benchmarks that actually drive model choice in this stack.** v4.0 surveyed eight benchmark families; v5.0 keeps three, all from one independent evaluator: **Artificial Analysis Intelligence Index v5.0.2**, **Terminal-Bench 4.1** (AA's run) and **Terminal-Bench 2.1** (kept only as a bridge, to show how far the older test has saturated). Each row now carries **list price**, **OpenCode Go tier and requests per 5 hours**, and **Go data retention** beside the scores. **New sections:** an allowance-per-request view of every Go model, a dominance check (which Go models are beaten on all three axes by another Go model), and **recommendations for `opencode.jsonc` and for Claude Code** — agents, subagents and commands. + Gemini 4 Neon · Amazon Ergo · MiniMax M4 · GLM-5.4 · Go tiers re-read from the live Console (Kimi K3.1 Pro $15 → $60, GLM-5.3 $15 → $200).
>
> 📝 **v4.0:** AA v5 re-base, eight benchmark families, local tier. **v3.2:** full open-weight rosters. **v3.0:** verification-status method.
>
> 🗂️ **Dropped from this edition (still in v4.0 for reference):** FrontierCode 2.0, SWE-bench Verified / Pro, GPQA Diamond, HLE / HLE-Diamond, AIME 2026, Arena, the local tier.

---

## ⚠️ Read This First

Same commission as v4.0: *confirm every datum from trustworthy sources; assume nothing.*

**1. One evaluator for every score.** All Index, Terminal-Bench 4.1 and Terminal-Bench 2.1 figures were read from Artificial Analysis's live leaderboards on **December 5, 2026**, with every model selected on each chart (166 Index entries, 293 TB 4.1 entries, 243 TB 2.1 entries). AA runs every evaluation itself. ✅

**2. The Index includes Terminal-Bench 4.1 — they are not independent.** AA Intelligence Index v5.0.2 averages four categories at 25% each:

| Category (25% each) | Evaluations (weight) |
|:---|:---|
| Knowledge work | AA-Briefcase v1.1 (15%) · AutomationBench-AA (5%) · GDP.pdf (5%) |
| Coding | FrontierCode-AA 2.0 (15%) · **Terminal-Bench 4.1 (10%)** |
| Science | Terminal-Bench-Science 0.1 (15%) · CritPt v2 hard subset (10%) |
| General | AA-Omniscience v1.1 (15%) · HLE-Diamond (10%) |

✅ (AA methodology page). **Read the Index as "how well it reasons and plans", and TB 4.1 as "how well it drives a terminal."** Planning slots should weigh the Index; build and test slots should weigh TB 4.1.

**3. Terminal-Bench 4.1 = the same 66 tasks as 4.0 with updated verifiers.** AA runs all 66 with the **mini-swe-agent** harness and reports **pass@1 averaged over three repeats** per task. ✅ That is **neither OpenCode nor Claude Code** — your harness will score differently, so treat gaps under ~5 points as noise and test on your own tasks.

**4. Terminal-Bench 2.1 is a bridge, not a ranking.** 89 older tasks. Most models released since mid-September — Opus 5.5, Sonnet 5.5, GPT-6.2, Gemini 4, Kimi K3.1 Pro, MiniMax M4, GLM-5.4, DeepSeek V4.1 Flash — have **no TB 2.1 score**. It is kept to show (a) how older models compare and (b) why 2.1 no longer separates the top (section 3️⃣).

**5. Effort settings.** Each row shows the effort setting that gave the model its **best Index score**, and the TB 4.1 score **at that same setting**. If another setting scored higher on TB 4.1 it is shown in brackets. TB 2.1 shows the model's best setting on that chart.

**6. Missing data shows as "—", not as a deleted row.**

| Marker | Meaning |
|:---:|:---|
| ✅ | **Primary source** — vendor pricing page / docs / Console, or the evaluator's own leaderboard |
| 🟡 | **Corroborated** — two or more independent trackers agree |
| ⚠️ | **Disputed, single-sourced, or carried from v4.0 without re-check** |
| — | **No published score** (or benchmark not run on that model) |

> ⚠️ **Author disclosure:** compiled by Claude (Anthropic). Anthropic models lead the Index and are recommended for the Claude Code harness below. Every score is AA's, and the places where Anthropic does **not** lead — Terminal-Bench 4.1 (Kimi K3.1 Pro, GPT-6.2 Astra, Gemini 4 Carbon), and price per token — are shown with equal prominence.

---

## 🎯 Bottom Line (read this if nothing else)

| Question | 🥇 Best pick | 🥈 Runner-up | Basis |
|:---|:---|:---|:---|
| Smartest overall (paid) | **Claude Fable 5.2** (max) — Index 65 | GPT-6.2 Astra / Gemini 4 Neon — 62 | AA Index v5.0.2 |
| Best terminal agent, any licence | **Kimi K3.1 Pro** — TB 4.1 68.2% | GPT-6.2 Astra (xhigh) / Gemini 4 Carbon — 66.2% | AA TB 4.1 |
| Best on your Go plan for hard work | **Kimi K3.1 Pro** — 47 / 68.2%, $60 tier | **MiniMax M4** — 47 / 56.1%, $15 tier | Index / TB 4.1 / tier |
| Best on your Go plan per request | **GLM-5.3** — 32 / 40.9%, ~2,640 req/5 h | **DeepSeek V4.1 Flash 1017** — 32 / 32.3%, ~43,300 req/5 h | Dominance check, §4 |
| Best Claude model for Claude Code planning | **Opus 5.5** — Index 59 | Sonnet 5.5 — 55 | AA Index v5.0.2 |
| Best Claude model for Claude Code execution | **Sonnet 5.5** — TB 4.1 65.2% at half Opus's price | Opus 5.5 (xhigh) — 59.6% | AA TB 4.1 |
| **Drop from your Go ladder** | **GLM-5.4** (beaten by M4 on all three axes) | **DeepSeek V4 Pro** (beaten by GLM-5.3 on all three) | §4 |

---

## 📋 What Changed Since November 18, 2026

| Date | Change | Status |
|:---|:---|:---:|
| Nov 18 | **Gemini 4 Neon** — $3 / $15, mid-size Gemini 4 between Hydrogen and Carbon | 🟡 |
| Nov–Dec | **AA Intelligence Index v5.0.1 → v5.0.2**; the coding category now uses **Terminal-Bench 4.1** | ✅ |
| Dec 1 | **Gemini 4 Carbon and Argon** introductory price ends: $2 / $10 → **$4 / $20** | 🟡 (Argon ✅ on Go's price list) |
| Dec 1 | **Amazon Ergo** — open weights (Amazon Ergo Open-Weights License), 1.1T total / 55B active, $1 / $3 on Bedrock | 🟡 |
| Dec 2 | **GLM-5.4** callable on Z.ai's API at GLM-5.3's rates, $1.40 / $4.40; AA lists it as closed weights | ⚠️ (Go price ✅) |
| Dec 3 | **MiniMax M4** — $0.80 / $3.10, 1M context; MiniMax calls it open-weight but **no weights published** as of Dec 5 | ✅ price · 🟡 weights |
| by Dec 5 | **OpenCode Go tiers changed**: Kimi K3.1 Pro **$15 → $60** (147 → 588 req/5 h); GLM-5.3 **$15 → $200** (→ 2,640 req/5 h); GLM-5.2 **no longer in the Console limits table** | ✅ |

**Structural shift — the Go plan is now tiered $15 / $20 / $30 / $60 / $100 / $200**, not just $15 / $60. Because every Go model draws on one shared allowance, **the tier changes which model is cheap to run**, independently of its token price. That is why this edition adds requests-per-window and a dominance check beside the scores.

---

# 1️⃣ The Ranking — Paid / Closed Weights

Sorted by AA Intelligence Index v5.0.2. Go column = monthly limit tier · estimated requests per 5 hours on the **Go** plan ($10/mo), from the live Console.

| # | Model (effort) | Creator | AA Index | TB 4.1 | TB 2.1 | Input $/1M | Output $/1M | Go tier · req/5 h | Status |
|:---:|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | **Claude Fable 5.2** (max) † | Anthropic | **65** | 61.6% | — | $8.00 | $40.00 | — | ✅ |
| 2 | **GPT-6.2 Astra** (max) | OpenAI | **62** | 64.6% *(xhigh 66.2%)* | — | $8.00 | $40.00 | — | ✅ |
| 2= | **Gemini 4 Neon** (xhigh) | Google | **62** | 65.2% | — | $3.00 | $15.00 | — | ✅ score · 🟡 price |
| 4 | **Gemini 4 Carbon** (high) | Google | 60 | **66.2%** | — | $4.00 | $20.00 | — | ✅ score · 🟡 price |
| 5 | **Claude Opus 5.5** (max) | Anthropic | 59 | 59.1% *(xhigh 59.6%)* | — | $4.00 | $20.00 | — | ✅ |
| 6 | GPT-6.2 Sol (max) | OpenAI | 57 | 60.1% | — | $2.00 | $10.00 | — | ✅ |
| 7 | **Claude Sonnet 5.5** (max) | Anthropic | 55 | **65.2%** | — | $2.00 | $10.00 | — | ✅ |
| 8 | Gemini 4 Hydrogen (xhigh) | Google | 54 | 55.1% *(high 56.1%)* | — | $1.50 | $7.50 | — | ✅ score · 🟡 price |
| 9 | GPT-6.1 Terra (max) | OpenAI | 51 | 56.6% | — | $1.00 | $5.00 | — | ✅ score · 🟡 price |
| 9= | Gemini 4 Argon (high) | Google | 51 | 58.1% | — | $4.00 | $20.00 | $15 · 142 *(Not ZDR)* | ✅ |
| 11 | Muse Wonder Full (max) | Meta | 50 | 55.6% | — | — | — | — | ✅ score |
| 12 | **MiniMax M4** ‡ | MiniMax | **47** | **56.1%** | — | $0.80 | $3.10 | **$15 · 790** | ✅ |
| 13 | Qwen4 Max | Alibaba | 43 | 47.5% | — | $1.50 | $4.50 | $15 · 463 | ✅ |
| 14 | GLM-5.4 (max) | Z.ai | 42 | 46.5% | — | $1.40 | $4.40 | $15 · 198 | ✅ |
| 15 | Step 5 | StepFun | 40 | 44.4% | — | $1.00 | $2.70 | $15 · 426 | ✅ |
| 16 | Claude Haiku 5.5 (max) | Anthropic | 37 | 33.3% | — | $0.10 | $0.50 | $15 · 3,850 *(Not ZDR)* | ✅ |
| 16= | Muse Spark 1.3 (max) | Meta | 37 | 33.3% | 85.4% *(xhigh)* | — | — | Contributor only *(trains on data)* | ✅ score |
| 18 | Grok 4.7 (xhigh) | xAI | 35 | 24.2% *(high 24.7%)* | — | $2.00 | $6.00 | $15 · 169 *(Not ZDR)* | ✅ |
| 19 | Qwen3.8 Max (0902) ¶ | Alibaba | 34 | 38.9% | 88.8% | $2.00 | $6.00 | $15 · 162 | ✅ score · ⚠️ version |
| 20 | GPT-6 Luna (max) | OpenAI | 28 | 12.6% | — | $0.10 | $0.50 | $15 · 4,230 *(Not ZDR)* | ✅ |
| 21 | GPT-5.6 Luna (max) | OpenAI | 24 | 11.6% | 80.9% | $0.20 | $1.20 | $15 · 2,050 *(Not ZDR)* | ✅ |
| *ref* | Claude Fable 5.1 (xhigh) | Anthropic | 50 | 55.6% | 91.4% *(max)* | — | — | — | ✅ |
| *ref* | GPT-6 Astra (max) | OpenAI | 57 | 59.1% *(xhigh 60.1%)* | 89.9% *(high)* | — | — | — | ✅ |
| *ref* | Claude Opus 5 (max) | Anthropic | 44 | 49.0% | 89.1% | — | — | — | ✅ |

> † AA lists Fable 5.2 as "Max, **Default Fallback**" — some refusal-flagged requests route to a fallback model. Treat it as a configuration result. ⚠️
>
> ‡ **MiniMax M4 counts as closed here** because AA classifies it so until weights ship. If MiniMax publishes them, it moves to the open table tied with Kimi K3.1 Pro on the Index.
>
> ¶ Go offers "Qwen3.8 Max" without a version tag. AA scores two versions: **Qwen3.8 Max (0902)** (34 / 38.9%) and an older **Qwen3.8 Max** (TB 4.1 19.2%, TB 2.1 81.3%, no Index row). Which one Go serves is not stated. ⚠️
>
> 🔑 **Value standouts in the top 12:** **Gemini 4 Neon** ties for #2 at $3 / $15 — cheaper per token than every model above it. **MiniMax M4** ($0.80 / $3.10) gets 80% of Opus 5.5's Index and 95% of its TB 4.1 for about a sixth of Opus's output price.

### Claude family — full rate card (for the Claude Code section)

| Model | Input | Cache hit | Output | Note | Status |
|:---|:---:|:---:|:---:|:---|:---:|
| Claude Fable 5.2 | $8.00 | $0.20 | $40.00 | Not the default model on any plan | ✅ (v4.0, Nov 18) |
| **Claude Opus 5.5** | **$4.00** | $0.20 | **$20.00** | No long-context surcharge; **Claude Code default on Pro** | ✅ (re-read Dec 5) |
| **Claude Sonnet 5.5** | **$2.00** | $0.10 | **$10.00** | No long-context surcharge | ✅ (re-read Dec 5) |
| Claude Haiku 5.5 | $0.10 | $0.01 | $0.50 | Whole request bills $0.50 / $2.50 once the prompt passes 100K | ✅ |

> 🔑 **Tokenizer caveat (unchanged from v4.0):** Claude 4.7 and later produce ~30% more tokens for the same text, so per-token comparisons against other vendors understate the Claude bill by roughly that much. ✅ On a **Pro subscription** in Claude Code the scarce resource is **allowance, not dollars** (ADR-002) — but Opus still drains it faster than Sonnet.

---

# 2️⃣ The Ranking — Open Weights

| # | Model (effort) | Creator | AA Index | TB 4.1 | TB 2.1 | Input $/1M | Output $/1M | Go tier · req/5 h | Licence | Status |
|:---:|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---|:---:|
| 1 | **Kimi K3.1 Pro** | Moonshot | **47** | **68.2%** 🥇 | — | $2.00 | $10.00 | **$60 · 588** | Custom | ✅ |
| 2 | **Amazon Ergo** | Amazon | **38** | **49.0%** | — | $1.00 | $3.00 *(Bedrock)* | — | Ergo Open-Weights | ✅ score · 🟡 price |
| 3 | Tencent Hy4 | Tencent | 35 | 37.9% | — | $0.834 | $2.501 | $60 · 2,710 | — | ✅ |
| 4 | DeepSeek V4.1 Flash 1017 (max) | DeepSeek | 32 | 32.3% | — | $0.15 *(peak $0.30)* | $0.60 *(peak $1.20)* | **$100 · 43,300** | MIT | ✅ |
| 4= | **GLM-5.3** (max) | Z.ai | 32 | **40.9%** | 83.9% | $1.40 | $4.40 | **$200 · 2,640** | Custom | ✅ |
| 6 | MiMo-V2.6-Pro | Xiaomi | 30 | 35.4% | — | $0.435 | $0.87 | $15 · 3,260 | Open | ✅ |
| 7 | MiniMax M3.1 Flash | MiniMax | 29 | 25.8% | — | $0.15 | $0.60 | $20 · 3,880 | Restricted *(v4.0)* | ✅ score · ⚠️ licence |
| 8 | GLM-5.3-Flash (max) | Z.ai | 28 | 32.8% | 84.3% | $0.15 | $0.50 | $60 · 6,320 | MIT | ✅ |
| 9 | MiMo-V2.6-Flash | Xiaomi | 27 | 23.7% | — | $0.14 | $0.28 | $60 · 30,100 | Open | ✅ |
| 10 | Mistral Large 4 (high) | Mistral | 26 | 24.7% | — | $1.36 | $4.18 | — | Mistral Ecosystem | ✅ score · ⚠️ price |
| 11 | Tencent Hy4 Flash | Tencent | 24 | 17.2% | — | $0.07 | $0.281 | $100 · 60,700 | — | ✅ |
| 12 | DeepSeek V4 Pro 0813 (max) § | DeepSeek | 23 | 14.1% | 78.7% | $0.66 *(peak $1.32)* | $1.98 *(peak $3.96)* | $15 · 1,040 | MIT | ✅ |
| 13 | Qwen3.8 27B (xhigh) | Alibaba | 20 | 5.6% | 79.8% | local | local | — | Apache 2.0 | ✅ |
| 14 | MiniMax M3 | MiniMax | 19 | 2.0% | 65.2% | $0.30 | $1.20 | $60 · 3,210 | Community | ✅ |
| 15 | Kimi K3 (low) | Moonshot | 17 | 12.6% | 85.0% *(max)* | $3.00 | $15.00 | $15 · 98 | Custom | ✅ |
| — | GLM-5.2 (max) | Z.ai | — *(no v5 row)* | 1.0% | 77.9% | $1.40 | $4.40 | **gone from Go limits** | MIT | ✅ score · 🟡 price |
| — | Gemma 4 31B | Google | 4 | 0.0% | 43.4% | local | local | — | Apache 2.0 | ✅ |
| — | gpt-oss-120b (high) | OpenAI | 4 | 0.0% | 26.2% | local | local | — | Apache 2.0 | ✅ |
| — | Qwen3.5 9B *(removed from your stack, Nov)* | Alibaba | — | 0.5% | 29.2% | local | local | — | Apache 2.0 | ✅ |

> § Go lists "DeepSeek V4 Pro" without a version; AA scores both **V4 Pro 0813** (above) and an older **V4 Pro (max)** (TB 2.1 64.0%, no Index row). The 0813 row is assumed to be the one Go serves. ⚠️
>
> 🔑 **The open tier splits in two.** Kimi K3.1 Pro is the **only** open model at the frontier — it ties MiniMax M4 on the Index and **beats every model, paid or open, on TB 4.1**. Below it there is a 9-point gap on the Index to Amazon Ergo, then a dense pack at 27–35 where the choice is about **price and Go tier**, not capability.

---

# 3️⃣ Terminal-Bench 2.1 vs 4.1 — Why Only 4.1 Ranks

Across **168 model/effort setups that AA ran on both versions**:

| Measure | TB 2.1 | TB 4.1 |
|:---|:---:|:---:|
| Mean score | **54.1%** | **9.0%** |
| Setups scoring ≥ 80% on 2.1 | 46 | — |
| What those 46 score on 4.1 | — | **5.1% – 60.1%** |
| Rank agreement (Spearman) | 0.77 | |

**What it means:** the two tests still agree on rough order, but **2.1 is saturated at the top** — 46 setups sit within ~11 points of each other on 2.1 and are spread across 55 points on 4.1. A 2.1 score above 80% tells you almost nothing about how a model handles today's harder terminal work.

### Your models and the bridge rows (same effort setting on both)

| Model (effort) | TB 2.1 | TB 4.1 | Drop |
|:---|:---:|:---:|:---:|
| Claude Fable 5.1 (max) | 91.4% | 53.5% | −37.9 |
| GPT-6 Astra (xhigh) | 89.1% | 60.1% | −29.0 |
| Claude Opus 5 (max) | 89.1% | 49.0% | −40.1 |
| Qwen3.8 Max (0902) | 88.8% | 38.9% | −49.9 |
| Kimi K3 (max) | 85.0% | 12.6% | −72.4 |
| GLM-5.3-Flash (max) | 84.3% | 32.8% | −51.5 |
| **GLM-5.3 (max)** | **83.9%** | **40.9%** | −43.0 |
| DeepSeek V4 Pro 0813 (max) | 78.7% | 14.1% | −64.6 |
| GLM-5.2 (max) | 77.9% | 1.0% | −76.9 |
| MiniMax M3 | 65.2% | 2.0% | −63.2 |
| Qwen3.5 9B | 29.2% | 0.5% | −28.7 |

> 🔑 **The drop is not uniform.** Frontier models lose ~30–40 points; mid-2026 open models lose 60–77. **GLM-5.3 holds up best of the open models** (40.9% on 4.1), which is the evidence behind keeping it as the high-volume workhorse below. GLM-5.2, MiniMax M3 and Kimi K3 — all previously in your config — fall to near zero on 4.1. Their v4.0-era standing rested on 2.1.

---

# 4️⃣ Cost and the OpenCode Go Allowance

### How the allowance works (re-verified)

All Go models draw on **one shared allowance** — the Console now states "All Go models draw on the same limits." ✅ A model's **tier** is how much of that allowance it would use in a month if it were the only model used, so each **$1 of list-price usage costs 1/tier of the month**: ~6.7% on a $15 model, ~1.7% on $60, ~1.0% on $100, ~0.5% on $200. Windows: **20% of the allowance per 5 hours, 50% per week** (resets Monday 00:00 UTC). With **Extra Usage OFF**, Go blocks at the limit instead of billing. ✅

The Console's **requests per 5 hours** already folds in each model's token price and typical request size, so it is the cleanest per-request cost measure. Per month ≈ 5× the 5-hour figure.

### Every 0-day-retention Go model with an AA score

| Go model | AA Index | TB 4.1 | Tier | Req / 5 h | ~Req / month | Allowance per 100 requests | Beaten on all three by |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| **Kimi K3.1 Pro** | **47** | **68.2%** | $60 | 588 | 2,940 | 3.4% | — |
| **MiniMax M4** | **47** | 56.1% | $15 | 790 | 3,950 | 2.5% | — |
| Qwen4 Max | 43 | 47.5% | $15 | 463 | 2,315 | 4.3% | Kimi K3.1 Pro, MiniMax M4 |
| GLM-5.4 | 42 | 46.5% | $15 | 198 | 990 | **10.1%** | Kimi K3.1 Pro, **MiniMax M4**, Qwen4 Max |
| Step 5 | 40 | 44.4% | $15 | 426 | 2,130 | 4.7% | Kimi K3.1 Pro, MiniMax M4, Qwen4 Max |
| **Tencent Hy4** | 35 | 37.9% | $60 | 2,710 | 13,550 | 0.74% | — |
| Qwen3.8 Max (0902) | 34 | 38.9% | $15 | 162 | 810 | 12.3% | Kimi, M4, Qwen4 Max, GLM-5.4, Step 5 |
| **GLM-5.3** | 32 | **40.9%** | $200 | 2,640 | 13,200 | 0.76% | — |
| **DeepSeek V4.1 Flash 1017** | 32 | 32.3% | $100 | 43,300 | 216,500 | **0.046%** | — |
| **MiMo-V2.6-Pro** | 30 | 35.4% | $15 | 3,260 | 16,300 | 0.61% | — |
| MiniMax M3.1 Flash | 29 | 25.8% | $20 | 3,880 | 19,400 | 0.52% | DeepSeek V4.1 Flash 1017 |
| **GLM-5.3-Flash** | 28 | 32.8% | $60 | 6,320 | 31,600 | 0.32% | — |
| MiMo-V2.6-Flash | 27 | 23.7% | $60 | 30,100 | 150,500 | 0.066% | DeepSeek V4.1 Flash 1017 |
| **Tencent Hy4 Flash** | 24 | 17.2% | $100 | 60,700 | 303,500 | 0.033% | — |
| DeepSeek V4 Pro 0813 | 23 | 14.1% | $15 | 1,040 | 5,200 | 1.9% | **GLM-5.3**, Hy4, DeepSeek V4.1 Flash, MiMo-V2.6-Pro, + 4 more |
| MiniMax M3 | 19 | 2.0% | $60 | 3,210 | 16,050 | 0.62% | DeepSeek V4.1 Flash, MiMo-V2.6-Pro, + 4 more |
| Kimi K3 | 17 | 12.6% | $15 | 98 | 490 | 20.4% | every model above |

✅ Console (limits, privacy, pricing tabs, read Dec 5) · ✅ AA scores. **Bold rows = the efficient set** (no other 0-day Go model beats them on Index, TB 4.1 *and* requests at once).

**Not in the table, on purpose:** Gemini 4 Argon, Grok 4.7, Claude Haiku 5.5, GPT-6 Luna and GPT-5.6 Luna show **"Not ZDR"**, and the Muse Spark / Beam / Iceman *Contributor* models **train on your data**. ✅ CORRECTION 67 already limits Go models to repository code and synthetic data; the v4.0 rule adds that every model in your config should still be a 0-day row.

> 🔑 **Three findings that change the config:**
> 1. **Kimi K3.1 Pro now costs only ~1.34× MiniMax M4 per request** (588 vs 790 req/5 h). At $15 it cost ~5×. The "scarce, ration it" rule in `opencode.jsonc` no longer holds.
> 2. **GLM-5.4 is beaten by MiniMax M4 on all three axes** — lower Index (42 vs 47), lower TB 4.1 (46.5% vs 56.1%), and a quarter of the requests (198 vs 790). It is the scarcest model in your config and has no slot it wins.
> 3. **DeepSeek V4 Pro is beaten by GLM-5.3 on all three** (23 vs 32, 14.1% vs 40.9%, 1,040 vs 2,640 req/5 h).

---

# 5️⃣ Recommendations — OpenCode (`opencode.jsonc`)

**Rules used:** (a) spend quality where an error propagates — planning, review, hard builds; (b) put high-volume or mechanical work on allowance-cheap models; (c) 0-day-retention models only (v4.0 rule, on top of C67's code-and-synthetic-data limit); (d) never assign a model that another Go model beats on all three axes. **Nothing below is applied — each line needs your approval.**

### Primary agents and built-in helpers

| Slot | Today (Dec 5 config) | 🥇 Recommended | 🥈 Alternative | Why |
|:---|:---|:---|:---|:---|
| `model` (default) | `minimax-m4` | **keep `minimax-m4`** | — | Ties for best Index on Go at a $15 tier |
| `plan-cloud` | `minimax-m4#thinking` | **keep** | `kimi-k3.1-pro#high` | Planning weighs the Index, and M4 ties Kimi there (47) at ~0.74× the allowance per request |
| `plan-cloud-hard` | `kimi-k3.1-pro#high` | **keep** | — | Same Index as M4 plus the best TB 4.1; low volume |
| `build` | `minimax-m4#thinking` | **keep for the A/B trial**, then decide | `kimi-k3.1-pro#high` | Kimi leads M4 by 12.1 points on TB 4.1 and now costs only ~1.34× per request — the trial decides (rule below) |
| `build-hard` | `kimi-k3.1-pro#high` | **keep** | — | #1 on TB 4.1 |
| `build-gated` | `minimax-m4#thinking` | **keep** | — | Per-edit approval keeps volume low; the human is the gate |
| `title` | `glm-5.3` | **`glm-5.3-flash`** | keep `glm-5.3` | Titles are trivial; Flash gives ~2.4× the requests per window (6,320 vs 2,640), 0-day retention |
| `explore` (read-only search) | `glm-5.3` | **`deepseek-v4.1-flash`** ‡ | keep `glm-5.3` | Same Index as GLM-5.3 (32) at ~16× the requests per window; explore reads, it doesn't drive a terminal |
| `general` (edits + shell) | `glm-5.3` | **keep `glm-5.3`** | `tencent hy4` ‡ | Best TB 4.1 among the allowance-cheap models (40.9%) |

‡ Confirm the exact slug with `/models` before using it. DeepSeek models on Go need **Region = Global** in Settings › Privacy, and DeepSeek's zero-retention agreement on Go is renewed monthly (valid to **Dec 31, 2026** per the Go docs). ⚠️

### Markdown subagents (`.opencode/agents/*.md` frontmatter `model:`)

| Subagent | Role | 🥇 Recommended | 🥈 Alternative | Why |
|:---|:---|:---|:---|:---|
| `pattern-scout` | Read-only pattern discovery for ADRs | **`kimi-k3.1-pro#high`** | `minimax-m4#thinking` | Mirrors the Opus-only rule in Claude Code (ADR-002): the best Go model, low volume |
| `security-auditor` | Read-only audit | **`kimi-k3.1-pro#high`** | `minimax-m4#thinking` | High stakes, low volume. **If it still runs MiniMax M3** (memory record, Dec): move it — M3 scores 19 / 2.0% |
| `eval-guardian` | Runs test commands | **`minimax-m4#thinking`** | `kimi-k3.1-pro#high` | Terminal work → TB 4.1; M4 at a $15 tier |
| `docs-sync` | Read-only doc drift | **`glm-5.3`** | `minimax-m4` | Comparison work; allowance-cheap |
| `docs-fix` | Edits docs | **`glm-5.3`** | `minimax-m4` | Same |
| `learn` | Tutor, `edit: deny` | **`minimax-m4#thinking`** | `glm-5.3` | Today labelled GLM-5.4 — the model M4 beats on all three axes |

### Commands (`.opencode/commands/*.md` — `model:` overrides the routed agent's model)

All commands route to `plan-cloud` (M4) today. Pin a model **only where it changes the outcome or the cost**:

| Command | 🥇 Recommended model | Why |
|:---|:---|:---|
| `/review` | **`kimi-k3.1-pro#high`** | Review is where a missed defect costs most; Kimi is #1 on TB 4.1 |
| `/task-brief` | keep `plan-cloud` (M4); run from `plan-cloud-hard` for ADR-worthy work | Planning weighs the Index — tie |
| `/test`, `/eval` | **`glm-5.3`** | The `!` template runs the tests; the model only reads output — cheap is fine |
| `/commit-msg`, `/labels` | **`glm-5.3-flash`** | Mechanical; ~2.4× GLM-5.3's requests |
| `/draft-issue`, `/pr-prep`, `/readme` | keep `plan-cloud` (M4) | Writing quality; low volume |

> ⚠️ C39 §11 still applies: a command with `agent:` or `model:` runs with **that** agent's permissions and model, whatever agent you call it from. And the V2 footer rule: check the footer model before relying on any pin.

### Ladder clean-up

| Action | Model | Reason | Falsifier |
|:---|:---|:---|:---|
| **Retire** from `providers.opencode-go` + OpenRouter twin | `glm-5.4` | Beaten by M4 on all three axes; scarcest allowance (10.1% per 100 requests) | Re-add if AA rescores it above M4 on Index **or** TB 4.1 |
| **Retire** | `deepseek-v4-pro` | Beaten by GLM-5.3 on all three | Same rule vs GLM-5.3 |
| **Add** (if adopted above) | `glm-5.3-flash`, `deepseek-v4.1-flash` | Title / explore / mechanical commands | Drop if titles or search quality visibly degrade |
| **Keep** | `minimax-m4`, `kimi-k3.1-pro`, `glm-5.3` | Efficient set; cover every slot | — |

**`build` vs `build-hard` decision rule (unchanged trial, new economics):** after ~10 hard tasks, **promote Kimi K3.1 Pro to `build`** if it needs clearly fewer review fixes *and* Go usage stays under ~50% by mid-week. Its per-request allowance cost is now close enough to M4's that the decision should rest on review fixes, not on rationing.

---

# 6️⃣ Recommendations — Claude Code

**Context that drives the picks:** Pro plan · Claude Code is the **planner and reviewer** and the **only harness allowed to read real data** (C67) · since v2.1.280 the `default` alias resolves to **Opus 5.5 on Pro** · Opus 5.5, Sonnet 5.5 and Haiku 5.5 default to **`medium`** effort ✅ (Claude Code model-config docs).

**How Claude Code sets models** ✅ (Claude Code docs):
- **Session:** `"model"` in `.claude/settings.json`. Aliases: `opus` (Opus 5.5), `sonnet` (Sonnet 5.5), `haiku` (Haiku 5.5), `fable` (Fable 5.2), **`opusplan` = Opus in plan mode, Sonnet for execution**.
- **Effort:** `/effort <level>`, `--effort`, or the `effortLevel` settings key (`max` is not accepted there).
- **Subagents:** frontmatter `model:` (`sonnet` / `opus` / `haiku` / `fable` / full ID / `inherit`) and `effort:` (`low`…`max`). If `model` is omitted the subagent runs on the session's model. `CLAUDE_CODE_SUBAGENT_MODEL` sits below the frontmatter and does **not** change the built-in Explore and Plan subagents.
- **Commands / skills:** frontmatter `model:` and `effort:` apply **when you run `/name`**; when Claude invokes the skill itself, the session keeps its model. Legacy `.claude/commands/*.md` files take the same frontmatter.

### Session default

| Setting | Today (ADR-002) | 🥇 Recommended | 🥈 Alternative | Why |
|:---|:---|:---|:---|:---|
| `model` | Sonnet as floor and default | **`opusplan`** | `opus` | Planning weighs the Index (Opus 59 vs Sonnet 55); execution weighs TB 4.1 (Sonnet 65.2% vs Opus 59.1%) at half the price. `opusplan` gives each job its best model |
| `effortLevel` | unset (`medium`) | **leave `medium`** | — | Raise per agent/command, not globally — allowance is the scarce resource |

### Subagents (`.claude/agents/*.md`)

| Subagent | 🥇 `model` · `effort` | 🥈 Alternative | Why |
|:---|:---|:---|:---|
| `pattern-scout` | **`opus` · `high`** | `opus` · `medium` | Unchanged from ADR-002 — the one place Opus was already earned |
| `security-auditor` | **`opus` · `high`** | `sonnet` · `high` | High stakes, read-only, low volume. ⚠️ ADR-002 §6: a cyber-flagged request can move the session to a fallback model **and keep it there** — check the model in the transcript after any refusal |
| `eval-guardian` | **`sonnet` · `medium`** | `opus` · `medium` | Runs tests → TB 4.1, where Sonnet is the best Claude model |
| `docs-fix` | **`sonnet` · `medium`** | `haiku` · `medium` | Editing prose; Sonnet is enough |
| `docs-sync` | **`haiku` · `low`** | `sonnet` · `low` | Mechanical fan-out — ADR-002's Haiku rule. Each forked subagent opens its own context window |
| built-in Explore / Plan | **leave default** | — | Not changed by `CLAUDE_CODE_SUBAGENT_MODEL`; under `opusplan` Plan follows the session |

### Commands (`.claude/commands/*.md`)

| Command | 🥇 `model` · `effort` | Why |
|:---|:---|:---|
| `/task-brief` | **`opus` · `high`** | Gate 1 plan that OpenCode executes — errors propagate silently (C39 §7) |
| `/review` | **`opus` · `high`** | The reviewer gate; with Claude Code as sole reviewer of real-data repos, this is the highest-stakes call |
| `/test`, `/eval` | **`sonnet` · `medium`** | Terminal work; best Claude TB 4.1 |
| `/pr-prep`, `/draft-issue`, `/readme` | **`sonnet` · `medium`** | Writing; half Opus's price |
| `/commit-msg`, `/labels` | **`haiku` · `low`** | Mechanical |

### Example frontmatter (YAML — comments use `#`, never `<!-- -->`, per C39 §12)

```yaml
# .claude/agents/security-auditor.md
---
name: security-auditor
description: Read-only security review of the diff and touched modules.
model: opus      # ADR-002 amendment (Dec 2026): Opus for security-auditor
effort: high     # high, not max — max costs more and is not always better (v4.0)
tools: Read, Grep, Glob
---
```

```yaml
# .claude/commands/commit-msg.md
---
description: Draft a conventional commit message from the staged diff.
model: haiku     # mechanical — applies when you run /commit-msg
effort: low
---
```

`.claude/settings.json` (excerpt):

```json
{ "model": "opusplan" }
```

> 📐 **This amends ADR-002** (Sonnet as floor and default → `opusplan`; Opus extends from `pattern-scout` to `security-auditor`, `/task-brief` and `/review`). **Falsifier:** if `/usage` shows the Pro allowance running out before the weekly reset two weeks in a row, move `security-auditor` and `/review` back to Sonnet first, then the session default.
>
> 🚫 **Not recommended: Fable 5.2.** Highest Index (65), but $8 / $40, fallback accounting on its AA row, and Pro-plan availability in Claude Code was not verified for this edition.

---

# 📉 Corrections to the November 2026 (v4.0) Report

| # | v4.0 claim | December 5, 2026 status |
|:---:|:---|:---|
| 1 | AA Intelligence Index **v5.0.1** | ✅ **v5.0.2**; coding category now uses **TB 4.1** |
| 2 | Kimi K3.1 Pro AA 46; Gemini 4 Argon 50; Claude Fable 5.1 49; Haiku 5.5 36 | ✅ **47 · 51 · 50 · 37** on v5.0.2 |
| 3 | Terminal-Bench **4.0** (AA): Kimi K3.1 Pro 67.2%, Gemini 4 Carbon 65.2%, Sonnet 5.5 63.6% | ✅ **TB 4.1** (updated verifiers): **68.2% · 66.2% · 65.2%** — a test change, not a model change |
| 4 | Go: `kimi-k3.1-pro` **$15 · 147** req/5 h | ✅ **$60 · 588** |
| 5 | Go: `glm-5.3` **$15 · 198** req/5 h | ✅ **$200 · 2,640** (198 is now GLM-5.4's figure) |
| 6 | Go: `glm-5.2` **$60 · 792** | ✅ **No longer in the Console limits table** |
| 7 | Go: Gemini 4 Argon **$30 · 566** | ✅ **$15 · 142** on Go (566 is the Go Plus figure) |
| 8 | Go retention: Haiku 5.5 / GPT-6 Luna "30 days", Argon "55 days" | ✅ Console now shows **"Not ZDR"** (no day count) |
| 9 | Gemini 4 Carbon / Argon **$2 / $10** intro | 🟡 **$4 / $20** from Dec 1 (Argon ✅ on Go's price list) |
| 10 | Kimi K3 **~$2.50 / ~$14** | ✅ **$3 / $15** on Go's price list |
| 11 | DeepSeek ZDR on Go valid through **Nov 30** | ⚠️ Renewed to **Dec 31, 2026** per the Go docs |
| 12 | "Kimi K3.1 Pro strictly dominates Kimi K3 on Go — same $15 limit" | ✅ Still dominates; **no longer the same tier** ($60 vs $15) |

---

# 📝 Methodology & Sources

### Source hierarchy (unchanged)

1. **Vendor primary** — pricing pages, docs, the OpenCode Go Console
2. **Single-evaluator independent** — Artificial Analysis
3. **Multi-source aggregators** — only where two or more agree
4. **Rejected** — one aggregator, no primary trace

### Sources

| Source | Data used | Tier |
|:---|:---|:---:|
| artificialanalysis.ai — Intelligence Index v5.0.2, Terminal-Bench 4.1 and 2.1 evaluation pages (all models selected, read Dec 5) | Every score in this edition; open-weights flags | ✅ 2 |
| artificialanalysis.ai — methodology page | Index composition and weights | ✅ 2 |
| opencode.ai/console/go — Limits, Pricing, Privacy tabs (read Dec 5) | Tiers, requests per 5 h, Go list prices, retention | ✅ 1 |
| opencode.ai/docs/go | Shared allowance, windows, DeepSeek ZDR / Global region | ✅ 1 |
| platform.claude.com/docs (pricing) | Opus 5.5 / Sonnet 5.5 rates (re-read Dec 5); Fable 5.2 / Haiku 5.5 (v4.0) | ✅ 1 |
| code.claude.com/docs — model-config, sub-agents, skills | Aliases, `opusplan`, effort, frontmatter, subagent model order, Pro default | ✅ 1 |
| platform.minimax.io (pricing) | MiniMax M4 / M3 rates | ✅ 1 |
| api-docs.deepseek.com (pricing) | DeepSeek V4 Pro peak / off-peak | ✅ 1 |
| Moonshot pricing (via qcode.cc) | Kimi K3.1 Pro $2 / $10 | 🟡 |
| Google Gemini API pricing (via apidog, requesty, layer3labs, computingforgeeks, orbilontech, ecorpit) | Gemini 4 Neon $3 / $15; Carbon / Argon $4 / $20 from Dec 1 | 🟡 3 |
| AWS / Bedrock (via TechCrunch, CNBC coverage, smartscope, requesty) | Amazon Ergo release, licence, $1 / $3 | 🟡 3 |
| orcarouter (GLM-5.4 API launch) | GLM-5.4 Z.ai API date | ⚠️ 3 |
| v4.0 (Nov 18) | GPT-6.2 / 6.1 prices, Fable 5.2, Hydrogen, Mistral Large 4, licences | ✅ / 🟡 / ⚠️ as marked there |

### Caveats

1. **Harness dependence.** AA's TB 4.1 runs mini-swe-agent. OpenCode and Claude Code will score differently; test on 10–30 of your own tasks before a permanent change.
2. **Index ⊃ TB 4.1.** Don't add the two columns together as if they were independent evidence.
3. **Effort is configuration.** OpenCode `#thinking` / `#high` variants and Claude Code `effort:` do not map one-to-one to AA's effort labels.
4. **Go figures move.** Kimi K3.1 Pro's and GLM-5.3's tiers changed between Nov 18 and Dec 5. Re-read the Console before relying on any request estimate.
5. **Version ambiguity on Go.** "Qwen3.8 Max" and "DeepSeek V4 Pro" carry no version tag on the Console.
6. **Claude tokenizer (~30% more tokens)** still breaks naive per-token comparison.
7. **Open weights ≠ self-hostable** at 1T+ parameters (Kimi K3.1 Pro, Amazon Ergo).

### ❌ Still unverified

MiniMax M4 weight release date and licence · GLM-5.4 licence (AA lists closed) · Tencent Hy4 licence · which Qwen3.8 Max and DeepSeek V4 Pro versions Go serves · Fable 5.2 availability in Claude Code on Pro · whether `glm-5.3-flash` and `deepseek-v4.1-flash` support a `#thinking` variant on Go · OpenRouter slugs for `glm-5.3-flash` and `deepseek-v4.1-flash`.

---

> **Legend:** ✅ primary · 🟡 corroborated · ⚠️ disputed / single-sourced / carried from v4.0 · — no published score · *Not ZDR* = Go Console shows no zero-retention agreement
> **Last Updated:** December 5, 2026
> **Next Update:** re-read the Go Console and AA charts **before applying any recommendation above**, and again when MiniMax publishes M4 weights (moves M4 to the open table) or AA adds GLM-5.4 / Amazon Ergo cost-per-task rows.
