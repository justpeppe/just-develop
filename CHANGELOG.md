# just-develop

## 0.1.0

### Minor Changes

- 734cf79: The guardrail now also denies hook-skipping and history-rewriting git forms: `-c core.hooksPath`, `config core.hooksPath`, alias config, `rebase`, `update-ref`, `filter-branch`, `tag -d/-f`, `reset --keep/--merge`, `reflog expire/delete`, `SKIP=` env, and inline python/node or `Start-Process` calls to blocked git. Docs now call it a best-effort filter, not a security boundary.
- 446898f: Align manifests, multi-client hooks (Antigravity, Claude Code, Codex), and skills with client standards; rewrite `hooks/guardrail.py` modularly under 5k tokens/file (`git worktree` allowed, `merge` stays blocked); migrate `tests/` to `unittest` with `scripts/check_token_cap.py`; add `just-research`, `.just/archive/`, subagent token economy, and GitHub release automation.

## 0.0.1

### Initial Release

- Standalone, non-invasive cross-agent plugin for Claude Code, Codex, and Antigravity (`14` skills, `rules/AGENTS.md`, `hooks/guardrail.py`, and optional `examples/personal-config/`).
