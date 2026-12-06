---
name: just-setup
disable-model-invocation: true
description: "Inspect repo automations read-only and optionally apply local .just/ exclusions or additive docs (/just-setup)."
---

# just-setup

Run ONLY when explicitly requested by the user; do not auto-invoke.

Two phases. Phase 1 is always read-only and is the default. Phase 2 runs only after the user
confirms each action one at a time.

## Phase 1 — Cross-Client Readiness Audit (read-only)

Inspect, without modifying anything:

- Stack and manifests: `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, lockfiles.
- Test, lint, format, type-check, and build commands, plus CI workflows under `.github/workflows/`.
- Agent entrypoints and configs: `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.codex/`, `.agents/`,
  `.antigravity-plugin/`, `gemini-extension.json`, `.mcp.json`, and user-pointed files in `<home-dir>`.
- `.just/`, `docs/`, scripts, and Makefiles that encode project workflow.

Print a short repo profile and **at most 6 recommendations total** across these five areas (skip any
area with nothing concrete to improve; never pad to reach 6):

| Area | What to evaluate |
| --- | --- |
| Verification & CI | Missing, flaky, or unrecorded test, lint, format, type-check, or build commands |
| Agent Entrypoints & Portability | Duplicate `AGENTS.md`/`CLAUDE.md` conflicts, stale pointers, client incompatibilities |
| Local-State Safety | Unexcluded `.just/`, `.gitignore` pollution, secret or machine-path scan gaps |
| Deterministic Guardrails | Missing linter, formatter, pre-commit, or optional opt-in local safety hooks |
| MCP Servers & Plugins | Concrete cases where an MCP server or plugin removes repeated lookups or custom glue |

Each recommendation must include:

- **Observed signal:** `path:line` or exact command output.
- **Why:** the friction it removes, in one sentence.
- **Impact:** `High` or `Medium`.
- **Portable action + client mapping:** what to change, plus equivalents across Claude Code,
  Codex, Antigravity, Gemini CLI / Qwen Code, and `npx skills` when they differ.
- **Verified:** `YYYY-MM-DD` for directly inspected signals, `unverified` for inferred items.

End Phase 1 with the explicit sentence: **No files were modified.** Offer Phase 2 only if the user
asks to apply local hygiene. Never write a hook, linter, MCP config, or CI workflow automatically.

## Phase 2 — Strict opt-in apply (two safe actions)

Ask for confirmation before each action. If the user declines one action, continue with the other
only if they confirm it.

### Action 1 — local `.just/` exclusion

1. Resolve the exact exclude file with `git rev-parse --git-path info/exclude`. It works in main
   repositories, linked worktrees, and submodules.
2. If `.just/` is absent, append the single line `.just/` to that file. If it is already present,
   change nothing.
3. Never edit `.gitignore`, never commit the exclude file, and never create `.just/` content as part
   of this action.
4. Verify with Python or `grep -c` against that exact file, not with `git status -s`.

### Action 2 — additive `## Agent conventions` block

1. Choose the target file:
   - If `AGENTS.md` exists, update `AGENTS.md`, even when `CLAUDE.md` imports `@AGENTS.md`.
   - Else, if `CLAUDE.md` exists alone, update `CLAUDE.md`.
   - If neither exists and the user explicitly asks to create one, ask which file name
     (`AGENTS.md` or `CLAUDE.md`) before creating it.
2. Update `## Agent conventions` in place without overwriting surrounding team rules, wrapping the
   managed region in neutral HTML comment markers:

   ```markdown
   <!-- agent-conventions:start -->
   ## Agent conventions
   ...
   <!-- agent-conventions:end -->
   ```

3. If the markers already exist, replace only the content between them. If a plain
   `## Agent conventions` heading exists without markers, wrap that section rather than duplicating
   it.
4. Keep the block short: run commands, verification expectations, and local-state rules. Link to
   existing docs by relative path instead of copying them.
5. After writing, run `git diff --stat` and confirm only the confirmed instruction file changed.

## Done when

- Phase 1 reported verified signals and at most 6 recommendations, and stated that no files changed.
- If Action 1 ran, `.just/` appears once in `git rev-parse --git-path info/exclude`.
- If Action 2 ran, `git diff --stat` shows only the confirmed instruction file and the block is
  idempotent on a second run.
