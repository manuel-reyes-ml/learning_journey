> ⚠️ **Claude Code note — three harness facts change how you work.**
>
> - **Real data.** Claude models are approved to read real data, read-only, in the
>   proprietary repo (CORRECTION 67, with Daybright's approval). You may open
>   `data/raw|processed|outputs` there when a check needs it; every value you report is
>   masked, and nothing real goes into a file OpenCode reads.
> - **Rules.** A path-scoped rule loads only when you open a file that matches it, and
>   an audit of a `git diff` may open none. **Before you start, Read these in full:**
>   `.claude/rules/observability.md`, `.claude/rules/ai-sdk-patterns.md` and
>   `.claude/rules/cli-patterns.md`. They are the standard you audit against; OpenCode
>   inlines the same three into its copy of this agent.
> - **`.env*` reads are denied here, `.env.example` included** (`settings.json` and
>   `.claude/hooks/guard.py`). Report the "empty values" check as *unverified in this
>   harness*, and do not work around the deny through another command.
