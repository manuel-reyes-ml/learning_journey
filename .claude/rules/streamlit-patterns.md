---
paths:
  - "app/**/*.py"
  - "pages/**/*.py"
  - "**/streamlit*.py"
---

<!-- GENERATED FILE — DO NOT EDIT.
     Body:    .github/docs/prompts/rules/streamlit-patterns.md
     Scoping: the `globs:` field in that file
     Rebuild: make claude-rules

     `.claude/rules/` does not expand @path imports (ADR-0009), so this file
     carries a full copy of the rule body rather than a pointer to it.
-->

# Streamlit Patterns (Dashboard & AI UI)

> Scoped rules for Streamlit apps. Auto-attached when editing `app/` or `pages/` files.
> Reviewed Nov 2026: `st.navigation` layout aligned with `project-scaffold.md` (the
> legacy `pages/` directory and numbered prefixes are retired), and a streaming/guardrail rule.

---

## 🏗️ App Structure

```
# ✅ Multi-page app — st.Page + st.navigation (Streamlit's recommended method)
# project/
# ├── app/
# │   ├── main.py             # entrypoint + router: the file passed to `streamlit run`
# │   └── views/              # page scripts — deliberately NOT named `pages/`
# │       ├── overview.py
# │       ├── analysis.py
# │       ├── ai_chat.py
# │       └── settings.py
# └── src/                    # Business logic (NOT in app/)
```

```python
# app/main.py — order, titles, icons and URLs are declared here, not by file names
import streamlit as st

pg = st.navigation(
    {
        "Reports": [
            st.Page("views/overview.py", title="Overview", icon=":material/dashboard:", default=True),
            st.Page("views/analysis.py", title="Analysis"),
        ],
        "AI": [st.Page("views/ai_chat.py", title="Ask the data")],
        "Admin": [st.Page("views/settings.py", title="Settings")],
    }
)
pg.run()
```

### Key Rules
- **Business logic NEVER lives in `app/`** — views import from `src/`
- Entry point is `app/main.py` (matches the Dockerfile `CMD` in `project-scaffold.md`)
- **No `pages/` directory next to the entrypoint.** Once `st.navigation` runs, Streamlit
  ignores `pages/` and logs a warning that the two conflict. The `pages/` mechanism is
  legacy, and so are numbered file prefixes (`01_…`). Ordering lives in `st.navigation`.
- Config comes from `settings` (`pydantic-settings`), never `os.environ` and never
  `st.secrets` read directly in a page — see `observability.md`

---

## 💾 Caching Strategy

```python
import streamlit as st

# ✅ Cache data loading (returns NEW copy each call — safe for DataFrames)
@st.cache_data(ttl=3600)  # Cache for 1 hour
def load_data(filepath: str) -> pl.DataFrame:
    """Load and cache data. TTL prevents stale data."""
    return pl.read_parquet(filepath)

# ✅ Cache resource objects (returns SAME object — use for DB connections, clients)
@st.cache_resource
def get_llm_client():
    """Create and cache the LLM client (singleton, shared across reruns).

    Provider comes from settings.ai_provider — Claude by default; real data goes
    to Claude or Azure OpenAI only (settings.data_class). Never construct a client
    directly in a page.
    """
    from src.ai.provider import AIProvider
    return AIProvider()  # resolves provider from config; falls back to local
```

### Caching Rules
- `@st.cache_data` → DataFrames, query results, computed values (copies returned)
- **Cache collected frames, never a `pl.LazyFrame`** — a LazyFrame is an unexecuted
  plan, so caching one caches nothing and hides the cost. `.collect()` first.
- `st.dataframe()` and `st.line_chart()` render Polars frames natively; convert with
  `.to_pandas()` only for a library that demands it (see `python-core.md`)
- `@st.cache_resource` → DB connections, API clients, ML models (singleton)
- ❌ Don't cache functions with side effects (logging, writes, API mutations)
- ❌ Don't use `@st.cache_data` for unhashable objects (DB connections, clients)
- ❌ Don't forget TTL on data caches — stale data causes confusion

---

## 🧠 Session State

```python
# ✅ Initialize state once, use everywhere
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
    st.session_state.total_tokens = 0
    st.session_state.total_cost = 0.0

# ✅ Append AI responses to session state for conversation memory.
#    Store the validated Pydantic response, never the raw SDK payload.
st.session_state.chat_history.append({
    "role": "assistant",
    "content": response.answer,
    "tokens": response.tokens_used,
})
```

### Session State Rules
- ❌ Don't store large DataFrames in session state (use `@st.cache_data` instead)
- ❌ Don't assume session state persists across browser tabs
- ❌ Don't store secrets or unmasked PII in session state — it is not a safe boundary

---

## 🤖 Streamlit + LLM SDK Pattern

```python
# ✅ Keep business logic out of Streamlit views
# app/views/ai_chat.py calls src/ai/provider.py — never has SDK logic inline

# ✅ Configure logging ONCE per session — Streamlit reruns the script top-to-bottom
#    on every interaction, so a naive call would stack duplicate handlers.
@st.cache_resource
def _init_logging() -> bool:
    from src.observability.logging_setup import configure_logging
    configure_logging()  # console logs to stderr; Streamlit's own UI is unaffected
    return True

_init_logging()

# ✅ Show AI observability to users
st.sidebar.metric("Tokens Used", st.session_state.total_tokens)
st.sidebar.metric("Est. Cost", f"${st.session_state.total_cost:.4f}")

# ✅ Always show disclaimers for AI-generated content
st.caption("⚠️ AI-generated insight. Verify before acting.")
```

### Display boundary is a guardrail boundary
Nothing reaches `st.write`/`st.markdown` without having passed the response-side PII
scan and Pydantic validation in `src/ai/guardrails.py` (see `ai-sdk-patterns.md`).
Apply the Layer-3 masking helpers (`mask_ssn` et al.) to any participant-adjacent field
rendered on screen.

**`st.write_stream` is the easy way to break this.** It paints tokens as they arrive,
before any scan can run. Default: show a spinner, collect the full response, guard it,
then render. Only stream if every chunk goes through the scanner first (sentence-buffered),
and test that path the same way as the non-streaming one.

### Irreversible actions
Any Streamlit control that triggers an irreversible action (a write, an order, a
submission) requires an explicit confirmation step and must surface the kill-switch
state. A button is not a sign-off gate on its own.

---

## ✅ Streamlit Checklist (Before Commit)

- [ ] Business logic lives in `src/`, not in `app/`
- [ ] Navigation via `st.navigation` in `app/main.py`; no `pages/` dir beside it
- [ ] No unscanned `st.write_stream` of model output
- [ ] `@st.cache_data` has TTL on data-loading functions
- [ ] `@st.cache_resource` used for API clients / DB connections
- [ ] Client construction goes through `AIProvider` / `settings`, never a hardcoded SDK
- [ ] Session state initialized with `if key not in st.session_state`
- [ ] No secrets or unmasked PII in session state
- [ ] Rendered output has passed guardrail scan + Pydantic validation
- [ ] AI responses show disclaimer caption
- [ ] Sidebar shows observability metrics (tokens, cost)
- [ ] `configure_logging()` wrapped in `@st.cache_resource` (no duplicate handlers)
- [ ] Irreversible actions have an explicit confirmation gate
- [ ] App works without API key (graceful degradation)
