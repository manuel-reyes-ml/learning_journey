# 🚀 Projects

The six portfolio projects in one line each, with the learning that feeds them.\
Full write-ups (Production · Cost · Architecture, stacks and scope documents) live in **[data-portfolio](https://github.com/manuel-reyes-ml/data-portfolio)**.

**Shipping next:** DataVault S2 · PolicyPulse S1 · PostCheck S1, one flagship for each target role: Analytics Engineer · Data Engineer · AI Engineer.

AI is **powered** where the model does the core job and **assisted** where a deterministic core makes the decision.\
Status: ✅ live · 🏗️ in build · 📐 designed · 📅 planned · Roles: AE = Analytics Engineer · DE = Data Engineer · AI Eng = AI Engineer

| Project | What it is | Status | Learning that feeds it |
|---|---|---|---|
| **[DataVault](https://github.com/manuel-reyes-ml/data-portfolio#-datavault--ai-assisted-1099-data-platform)**<br>*AI-assisted 1099 data platform*<br>flagship · AE/DE | The live 1099-R reconciliation pipeline, hardened into a dbt-tested data platform | ✅ S1 live · 🏗️ S2 | Mode SQL · dbt Fundamentals → dbt Certified Developer Path · *The Data Warehouse Toolkit* · Snowflake Data Engineering · Google Business Intelligence · Astronomer (Airflow) |
| **[PostCheck](https://github.com/manuel-reyes-ml/data-portfolio#-postcheck--ai-powered-qa-review-agent)**<br>*AI-powered QA review agent*<br>flagship · AE/DE + AI Eng | Reviews posted distributions against the request and the SOP; every verdict feeds a dbt quality mart. Measured against my own Copilot reviewer | 📐 | Document AI · Pre-processing Unstructured Data for LLM Apps · Improving Accuracy of LLM Applications · Building with the Claude API · dbt Fundamentals (Stage 2) |
| **[PolicyPulse](https://github.com/manuel-reyes-ml/data-portfolio#-policypulse--ai-powered-policy-assistant)**<br>*AI-powered policy assistant*<br>flagship · AI Eng | Cited-answer RAG → GraphRAG over policy documents, with eval gates and a FastMCP server | 🏗️ | Building & Evaluating Advanced RAG · Introduction to MCP · IBM GenAI Engineering · Knowledge Graphs for RAG + Neo4j GraphAcademy (Stage 2) · Vercel AI SDK (Stage 2) |
| **[Crucible](https://github.com/manuel-reyes-ml/data-portfolio#-crucible--ai-assisted-trading-research)**<br>*AI-assisted trading research*<br>flagship · execution safety | Backtest → paper → live; a deterministic core owns every order, with human sign-off and a kill switch | 🏗️ | CS50P · MITx 6.00.1x · Databricks Academy (Stage 2) · LangChain Academy (Stage 3) |
| [AFC](https://github.com/manuel-reyes-ml/data-portfolio#-afc--ai-powered-predictive-trigger-analysis-supporting)<br>*AI-powered predictive trigger analysis*<br>supporting | Faithfulness-gated filing analysis + an ML event study, reported as calibrated lift, never returns | 🏗️ | Machine Learning Specialization (Ng) · *Machine Learning for Trading* (Jansen) · *AI Engineering* (Huyen) |
| [FormSense](https://github.com/manuel-reyes-ml/data-portfolio#-formsense--ai-powered-form-validator-supporting)<br>*AI-powered form validator*<br>supporting | Multimodal extraction of distribution forms against a frozen Pydantic contract | 📅 | Document AI · Pre-processing Unstructured Data for LLM Apps · Building with the Claude API |

Every project also draws on the shared foundations: uv, pre-commit, Git workflow, C4 + ADRs, Docker.\
Course links and status are in **[What I'm learning](../README.md#-what-im-learning)**; each scope document carries its project's full course take order.

**Backlog:** StreamSmart and Operations Demand Intelligence ([details](https://github.com/manuel-reyes-ml/data-portfolio#-backlog--shared-components)).

---

## 🧭 How the projects fit the plan

- **One system per project.** Each evolves Stage 1 → Stage 3 and is never rebuilt: Stage 2 adds the data-engineering layer, Stage 3 the applied-AI layer.
- **DataVault comes first.** Its Stage 2 hardening is the gate that ends Stage 1. Until it ships, analytics/data-engineering hours stay ≥ applied-AI hours every fortnight.
- **Ship, then search.** The broad job search opens when DataVault S2, PolicyPulse S1 and PostCheck S1 have all shipped. Until then, referral-led conversations only.
- **Priority when hours are scarce:** DataVault → PolicyPulse → Crucible. PostCheck runs alongside PolicyPulse at Stage 1 and DataVault at Stage 2, and never blocks the Stage 1 gate. AFC's evaluation core is small enough to publish early.
- **Same bar everywhere.** Flagship vs supporting is size, not quality: every repo meets the [production standard](https://github.com/manuel-reyes-ml/data-portfolio#️-production-standard).

---

[Portfolio write-ups](https://github.com/manuel-reyes-ml/data-portfolio) · [Learning journey](../README.md) · [Roadmap v10.0](https://manuel-reyes-ml.github.io/learning_journey/roadmap.html) · [GitHub profile](https://github.com/manuel-reyes-ml)
