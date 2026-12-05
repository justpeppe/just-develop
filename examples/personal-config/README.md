# Optional Personal Config Example (`just-agents-config`)

`just-develop` works out of the box as a non-invasive plugin without touching your project repos or global personal rules.

If you want to version your own personal preferences, language, tone, or experiments over time without affecting colleagues, keep them in a separate personal repo (for example `just-agents-config`) and link them into your client's global config (`~/.claude/CLAUDE.md`, `~/.gemini/GEMINI.md`, or `~/.codex/AGENTS.md`).

This folder is an optional starting point you can copy from:

- `flow.md`: personal track routing, branch discipline, backpressure, and circuit breaker rules.
- `shared/global.md`: shared engineering defaults (scope, commits, comments, secrets, evidence, prior art).
- `personal/global.md`: personal gate and freshness preferences.
- `profiles/`: optional experience-level presets (`junior.md`, `standard.md`, `expert.md`).

Keep personal preferences in your own repo and promote only universal, team-safe workflow improvements back to `just-develop`.
