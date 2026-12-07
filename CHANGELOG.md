# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-12-07

Easier for beginners and non-developers, with more careful engineering underneath. The scope stays
at 12 skills. Routing, review triggers, and stop behavior change.

### Added

- **Step 0 Preflight** in `just-develop`, also on direct invocation: it loads `just-ask`,
  `just-debug`, `just-aim-higher`, or `just-research` only when needed.
- **Thin-coordinator delegation** by task shape (exploration, caller tracing, test suites, noisy
  builds, multi-hypothesis triage), a named-field worker digest, one spot-check, and an honest
  `Delegation: inline (<reason>)` fallback on hosts without subagents.
- **Work without git or tests**: baseline copies before edits, new-file lists, unborn `HEAD`
  handling, a ratchet for already-failing suites, and manual checks when no suite exists.
- **Conventions gate** in `just-code-design`: judge the existing precedent first and refuse symptom
  patches.
- **`/just-setup` bounded standards research**, only for missing or conflicting targets and only after
  consent, with a fixed fetch budget.
- **`/just-setup` Action 3**: an opt-in, local `20,000 B` file-size ratchet as a git `pre-commit`
  hook, with a `--base` mode for CI.
- **`/just-rewind` rule intake**: a four-question gate for new rules and re-verification of factual
  claims in docs.

### Changed

- **Router**: matches the user's language and level, keeps exploratory questions from changing files,
  limits work to what was asked, leaves private env and key files unread, and sends news, releases,
  versions, APIs, and specs to `just-research`. Only zero-behavior edits (typos, wording, comments,
  formatting) skip skills; new code or files, behavior changes, and deletions call a skill before
  any write. When any part of a request is destructive, irreversible, or unspecified, it asks before
  touching any file, and an empty or missing answer is never taken as a yes.
- **Auto descriptions** rewritten so everyday wording reaches the right skill.
- **`just-research`**: dated primary sources, chat-only answers to casual questions, and an
  `Act now | Plan | Nothing` verdict when asked whether action is needed.
- **Plainer chat and fewer routine stops**: grouped questions, one closing message, and no approval
  stop for explicit, reversible, recoverable direct changes, which stay uncommitted until offered.
  Parallel worktrees no longer ask for consent; without native isolation, work runs sequentially.
  Irreversible actions still need an explicit yes.
- **Review**: the actual diff is classified at finish, `standard` no longer fires for new tests alone,
  localized diffs with no risk trigger get one cold pass and cross-module or risky diffs two, and
  findings use verified code pointers instead of a forced `path:line`.
- **Debug, TDD, and UI** checks: delegated triage, a clear rule for the fresh test author, approved
  examples as source of truth, a desktop and non-web path, and target size and undo checks.
- **File-size rule**: new files stay within `20,000 B`; large legacy files are not split unasked.
- **Skill anatomy & greenfield guard**: standardized the three skill shapes (`Step N —`, `Mode N —`,
  thematic checklists) with a `## Done when` footer across all 12 skills, and hardened
  `just-develop` Step 0 and Step 1 so empty or greenfield work never skips to a direct Track 2 edit.
- **Docs**: two-level `README.md` opening; `docs/portability.md` covers non-git folders, a personal
  profile layer, manual dry runs, and a warning against installing the skills twice for Google
  Antigravity.

### Fixed

- A small edit inside a legacy file already over `20,000 B` no longer fails the design rule.
- Finishing no longer dead-ends on a suite that was already failing, a folder without git, or a
  repository with no commit yet; a red suite is never reported as green.
- Direct changes with no plan now get a review decision based on what actually changed.
- `just-tdd` no longer calls the fresh test author both optional and required.
- `just-research` no longer requires a saved report for a casual question.

### Notes

- Still no default blocking hooks. The only local git hook is the one a user accepts in `/just-setup`.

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

[1.1.0]: https://github.com/justpeppe/just-develop/releases/tag/v1.1.0
[1.0.0]: https://github.com/justpeppe/just-develop/releases/tag/v1.0.0
