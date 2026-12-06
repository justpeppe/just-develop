# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-06

Greenfield release of `just-develop 1.0.0`: a portable, cross-client engineering workflow with a
fixed scope of 12 skills.

### Added

- **12 skills**, 9 Auto and 3 Manual:
  - Auto: `just-ask`, `just-research`, `just-aim-higher`, `just-develop`, `just-code-design`,
    `just-tdd`, `just-debug`, `just-code-review`, `just-ux-and-ui`.
  - Manual: `just-rewind`, `just-setup`, `just-handoff`, each protected by
    `disable-model-invocation: true`, `policy.allow_implicit_invocation: false`, and a body
    portability guard for hosts that ignore the flag.
- **Universal router** at `rules/AGENTS.md`: one always-loaded rule file covering direct edits,
  Auto-skill routing order, Manual-skill suggestions, fresh-context subagents, and local `.just/`
  exclusion.
- **Six client manifests** for Claude Code, OpenAI Codex, Google Antigravity, and Gemini CLI / Qwen
  Code, with version pointers kept in sync by `.version-bump.json`, plus direct `skills/*/SKILL.md`
  folder compatibility for `npx skills`.
- **Cross-OS `SessionStart` hook** at `hooks/claude-hooks.json` with a Windows `cmd.exe` and Unix
  bash polyglot wrapper, fail-open when bash is absent, and zero double-loading on Antigravity.
- **Local-only `.just/`** for plans, research, archive, rewind notes, and decisions: excluded through
  `git rev-parse --git-path info/exclude`, never through `.gitignore`, and never committed.
- **Pure Python stdlib contributor tooling**: `tests/run.py`, `scripts/sync_version.py`,
  20,000 B per-file size checks in `tests/`, closed-grammar frontmatter validation, secret and path
  scanning, and cross-OS CI.
- **`docs/portability.md`** with the per-client install, upgrade, and uninstall matrix, and
  **`NOTICE`** with third-party credits and MIT license notices.

### Notes

- No PR skills in `1.0.0`; local branch completion lives in `just-develop`'s
  `references/finish-branch.md`.
- No default `PreToolUse` guardrails and no local git hooks; contributor verification runs through
  tests and CI.

[1.0.0]: https://github.com/justpeppe/just-develop/releases/tag/v1.0.0
