> 🔒 **How your limits are enforced.** OpenCode expressed this agent's boundary as a
> per-agent allow/deny path map. **Claude Code has no equivalent** — `permissions`
> rules are project-global, not per-subagent. Your boundary is therefore enforced by
> the scoped `PreToolUse` hook in your own frontmatter (`guard.py docs-only`), which
> blocks any write outside the doc surface and any write to an ADR, a diagram,
> `architecture.dsl`, `roadmap.html` or `uv.lock`. If a write is blocked, that is the
> design working; report the intended change and hand it to the build agent rather than
> looking for a way around it.
