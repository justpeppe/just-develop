# Official Agent Standards Reference

Verified: `2026-12-05`. Every package decision in `just-develop` must follow these documented client standards rather than ad-hoc conventions.

## 1. Cross-Client Standards

### Agent Skills (`agentskills.io`)
- **Path:** `skills/<skill-name>/SKILL.md` (optional `scripts/`, `references/`, `examples/`, `resources/`).
- **Required YAML frontmatter:**
  - `name`: max 64 chars, lowercase `a-z`, `0-9`, `-`, matching parent directory name.
  - `description`: non-empty, max 1024 chars (`just-develop` enforces `<= 250 B` to keep context lean).
- **Optional fields:** `license`, `compatibility`, `metadata`, `allowed-tools` (plus `disable-model-invocation: true` supported by Claude Code, Codex, and Antigravity for manual-only commands).

### Project Instructions (`AGENTS.md` / `CLAUDE.md`)
- **Codex:** reads `~/.codex/AGENTS.md` and `AGENTS.md` root-to-leaf up to `project_doc_max_bytes` (default `32 KiB`).
- **Claude Code:** reads `CLAUDE.md` (or `@AGENTS.md`) at repo root and subdirectories.
- **Antigravity:** reads `AGENTS.md` / `GEMINI.md` and `.agents/rules/`.

## 2. Plugin Packaging Standards

| Client | Manifest | Skills | Rules | Hooks |
|---|---|---|---|---|
| **Claude Code** (`code.claude.com/docs`) | `.claude-plugin/plugin.json` (+ `marketplace.json`) | `skills/` | `CLAUDE.md` / `AGENTS.md` | `hooks/hooks.json` (using `${CLAUDE_PLUGIN_ROOT}`) |
| **Codex** (`developers.openai.com/codex`) | `.codex-plugin/plugin.json` | `skills/` | `AGENTS.md` | `hooks/` |
| **Antigravity** (`agy-customizations`) | `.antigravity-plugin/plugin.json` | `skills/` | `rules/AGENTS.md` | `hooks.json` at plugin root (or staged from `hooks/hooks.json` on Claude/Gemini import) |

## 3. Audit: Ad-Hoc Pieces to Eliminate in `just-develop`

1. **`flow.md` + `shared/global.md` + `personal/global.md` via `@` in `~/.claude/CLAUDE.md` + `scripts/sync-from-claude.py`:** custom single-machine mirroring bridge. Standard plugins deliver rules via `rules/AGENTS.md` / `AGENTS.md` / `SessionStart` without manual `~/.claude` edits or `sync-from-claude.py`.
2. **`~/.agents/profile/user.md` (`profiles/`):** custom convention not defined by any client spec. If kept, it must remain strictly optional (or be injected by a standard plugin hook), never required by core rules.
3. **`hooks/guardrail.py` (`--client agy|claude`):** custom adapter needed only because Claude Code and Antigravity use different `PreToolUse` JSON schemas; keep it strictly opt-in / isolated to compatible hosts.
