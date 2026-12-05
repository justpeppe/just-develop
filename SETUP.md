# Contributor & Local Hook Setup

Most users can install `just-develop` directly as a plugin or skill pack from [README.md](README.md) with zero extra setup. Follow this guide when developing `just-develop` itself or wiring `hooks/guardrail.py` manually on macOS, Linux, or Windows. `REPO` is the directory containing this file.

## Operating rules

- Resolve `PY` (`python` if available, else `python3`) and run repo scripts with `PY -X utf8 -I`.
- Back up existing local config files as `<file>.bak-<YYYYMMDD>` before editing.
- Keep machine paths, credentials, and personal configs out of `REPO`.

## Contributor Install

1. **Prerequisites:** `git`, `PY` (`python >= 3.10`), and your client (`~/.claude`, `~/.gemini/config`, or Codex).
   - **Optional CLI tools:** `ruff` (`pip install ruff`) for local `pre-commit` linting (`C901 <= 12`), and `ripgrep` (`rg`) for faster terminal search (macOS: `brew install ripgrep`; Linux: `apt`/`dnf`/`pacman install ripgrep`; Windows: `winget install BurntSushi.ripgrep.MSVC` or `scoop`/`choco install ripgrep`).
2. **Enable repo git hooks:**
   - `git -C REPO config core.hooksPath hooks/git`
   - `git -C REPO config fetch.prune true`
3. **Link skills locally (when testing from source):** link each `REPO/skills/just-*` folder into `~/.agents/skills/<name>` (symlink on Unix, NTFS junction on Windows), and mirror into `~/.claude/skills/<name>` if needed.
4. **Optional personal config (`just-agents-config`):** see `examples/personal-config/` if you want to version your own personal rules and profiles in a separate personal repo.
5. **Wire `hooks/guardrail.py` (optional `PreToolUse` safety filter):**
   - Claude Code (`~/.claude/settings.json` or `hooks/hooks.json`): `Bash|PowerShell|Read|Grep|Glob` matcher running `PY -X utf8 -I "REPO/hooks/guardrail.py" --client claude` (`onFailure: "block"`).
   - Antigravity (`~/.gemini/config/hooks.json` or root `hooks.json`): `PreToolUse` (`run_command|read_file|view_file|grep_search|find_by_name|call_mcp_tool`) running `PY -X utf8 -I REPO/hooks/guardrail.py --client agy` (unquoted path with `/` separators).
   - Codex (`hooks/hooks-codex.json`): `Bash` matcher running `PY -X utf8 -I "REPO/hooks/guardrail.py" --client codex`.
- **Verify:** run `PY -X utf8 -I "REPO/tests/run.py"`, `PY -X utf8 -I "REPO/scripts/check_token_cap.py"` (5,000-token staged-file cap), and tag-triggered releases via `.github/workflows/release.yml`.

## Project repository checklist

For small or exploratory repos, zero per-repo files are needed. When a repo needs team conventions, run `/just-setup` to apply only what fits:

1. Exclude local agent files (`.just/`, `CODING_STANDARDS.md`) in `.git/info/exclude`.
2. Edit only the repo's existing `CLAUDE.md` or `AGENTS.md` with stack, real test commands, and commit scopes.
3. Add `.pre-commit-config.yaml` only when the user opts in (`bytes // 4 <= 5000` cap on new staged source files, lint/tests).
4. Archive confirmed finished `.just/<slug>/` plans into `.just/archive/<YYYY-MM-DD>-<slug>/` (reopenable by moving back).
