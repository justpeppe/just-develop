---
name: just-setup
disable-model-invocation: true
description: "Inspect repo automations read-only and optionally apply local .just/ exclusions or additive docs (/just-setup)."
---

# just-setup

Run ONLY when explicitly requested by the user; do not auto-invoke.

Two phases. Phase 1 is always read-only and is the default. Phase 2 runs only after the user
confirms each action one at a time.

## Phase 1 — Read-only advisor (zero writes)

Inspect, without modifying anything:

- Stack and manifests: `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, lockfiles.
- Test, lint, format, type-check, and build commands, plus how CI runs them.
- CI workflows under `.github/workflows/` and any other CI configuration.
- Existing agent configuration: `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.codex/`, `.agents/`,
  `.mcp.json`, and equivalent files in `<home-dir>` when the user points at them.
- `.just/`, `docs/`, and existing scripts or Makefiles that encode team workflow.

Then print a short repo profile and **at most 8 recommendations total, at most 2 per category**. Skip
categories that do not apply; never pad to reach 8.

| Category | Examples |
| --- | --- |
| Hooks / Guardrails | Opt-in Claude `PreToolUse` git guardrail, `pre-commit` config, CI gate |
| Skills / Workflows | A missing workflow skill, a duplicated instruction, a stale command |
| Subagents | A repeated isolated task worth a standard subagent block |
| MCP Servers / Plugins | A server that removes manual lookups, a plugin that replaces custom glue |
| Local Repo Hygiene | `.just/` exclusion, additive `## Agent conventions` block |

Each recommendation must include:

- **Observed signal:** `path:line` or the exact command output.
- **Why:** the friction it removes, in one sentence.
- **Impact:** `High` or `Medium`.
- **Portable action + client mapping:** what to do, and the equivalent for Claude Code, Codex,
  Antigravity, Gemini CLI / Qwen Code, and `npx skills` when they differ.
- **Verified:** `YYYY-MM-DD` for what you inspected, `unverified` for anything you inferred.

End Phase 1 with the explicit sentence: **No files were modified.** Offer Phase 2 only if the user
asks to apply local hygiene. Never write a hook, linter, MCP, or CI file automatically.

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
2. Update the `## Agent conventions` section in place, without overwriting surrounding team rules.
   Wrap the managed region in HTML comment markers:

   ```markdown
   <!-- just-setup:start -->
   ## Agent conventions
   ...
   <!-- just-setup:end -->
   ```

3. If the markers already exist, replace only the content between them. If a plain
   `## Agent conventions` heading exists without markers, add the markers around that section
   instead of duplicating it.
4. Keep the block short: run commands, verification expectations, and local-state rules. Link to
   existing docs by relative path; do not copy them.
5. After writing, run `git diff --stat` and confirm it shows only the single confirmed instruction
   file.

## Done when

- Phase 1 reported verified signals and at most 8 recommendations, and stated that no files changed.
- If Action 1 ran, `.just/` appears once in `git rev-parse --git-path info/exclude`.
- If Action 2 ran, `git diff --stat` shows only the confirmed instruction file and the block is
  idempotent on a second run.
