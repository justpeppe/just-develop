# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.3.2] - 2026-12-09

Thin coordinator: plan tasks go to fresh workers one at a time, each model chosen by role, each task
checked by a different model.

### Changed

- **Worker per task (Tracks 3-4):** every plan task goes to a fresh worker, run sequentially;
  having already read the files is no longer a reason for the coordinator to do a task itself.
  The coordinator keeps decisions, approvals, and worker digests, so the main chat stays small.
- **Model tier by role** (`just-develop/references/delegation.md`): Fast for read-only lookups and
  digests, Execution for one task with a verify command, Strong for one-way, security, migration,
  and stuck debugging work and for reviewing Execution work. Claude Code mapping: haiku / sonnet /
  opus; other clients inherit the coordinator's model and say so.
- **Escalation:** a worker red twice is rerun one tier up once, then the circuit breaker stops and
  asks.
- **Independent verifier:** `Review: standard` reviewers run one tier above the author, so a
  different model checks the work (`Not checked: same-model verifier` otherwise); `quick` tasks get
  a coordinator Verify rerun plus one spot-checked claim.
- **No nested subagents:** steps that need one inside a task (such as the `just-tdd` Fresh Test
  Author) are dispatched by the coordinator as their own worker first.
- Parallel worktrees stay opt-in, unchanged.

## [1.3.1] - 2026-12-09

Clearer routing on borderline prompts, a dedicated plans folder, and archiving only what you pick.

### Added

- **First-run `/just-setup` hint:** the first time `just-develop` runs in a project with no
  setup trace, it adds two or three calm lines explaining `/just-setup` (read-only, changes nothing
  without a yes). It never runs it, never waits for the answer, and records `.just/setup.md` so the
  hint appears only once.
- **`/just-setup` Action 4:** opt-in skeleton for a personal `coding-standards` skill (your own
  cross-repo style; repo rules still win). Never preselected, never overwrites an existing file.

### Changed

- **Routing (`rules/AGENTS.md`):** on a tie, the earlier skill in the chain wins and the agent says
  which, instead of asking; cross-cutting skills sit on their own line; a question plus a change
  counts as a change. The router stays under its `1,200 B` cap.
- **Plans live in `.just/plans/<slug>/`** so plan names never collide with `prototype/`,
  `research/`, `rewind/`, `decisions/`, or `archive/`. Existing `.just/<slug>/` plans keep working.
- **Archive by choice:** at the end of a plan, the agent asks once which items (plan folder,
  matching prototype, cited research) to move to `.just/archive/`; silence moves nothing, and
  `.just/decisions/` is never archived, so earlier decisions are not repeated.

## [1.3.0] - 2026-12-08

Compute instead of guessing, deeper code-design principles, calibrated reviews, and local-first
guardrails, validated with local small-model A/B evals.

### Added

- **Script-backed compute protocol** (`just-develop/references/compute-with-scripts.md`), cited by
  `just-develop`, `just-debug`, `just-tdd`, `just-aim-higher`, and `just-code-review`: run a short
  read-only script for multi-step arithmetic, byte/unit budgets, date/timezone/DST intervals,
  regex, encoding, and hash checks; use the target runtime for language semantics (`node` for
  JavaScript); never install packages unasked; when execution is blocked, report
  `Not checked: not computed — <reason>` instead of estimating silently.

### Changed

- **`just-code-design` principles:** Make Illegal States Unrepresentable, Parse Don't Validate,
  Pure Core / Imperative Shell, YAGNI & AHA, Deep Modules, Chesterton's Fence, and Measure Before
  Optimizing, keeping the Safety Floor, `20,000 B` ratchet, and `TODO:` tradeoff guardrails.
- **`just-code-review` calibration:** explicit `Report when` / `Drop when` rules so reviews flag
  representable illegal states, unparsed external data, and I/O tangled with domain logic, while
  dropping noise on small helpers that isolate an I/O boundary.
- **`/just-setup` local guardrails:** recommends local linters, formatters, stack-appropriate strict
  type-checking, and complexity/safety lint rules before any remote CI.

### Fixed

- **`just-ux-and-ui`:** the `Not checked: modern-web-guidance not used` line is now required
  whenever the optional guidance was not used, including when it was never asked.

## [1.2.0] - 2026-12-08

Throwaway prototyping before production code, tighter plan challenging, faster clear-spec execution,
transparent optional web-guidance consent, and local-first PC verification across 13 skills
(`10` Auto, `3` Manual).

### Added

- **13th Auto skill `just-prototype`** (replacing inline Track 1 spikes in `just-develop`):
  - **Mode 1 — UI & Layout Variants:** single zero-build `.just/prototype/<slug>/index.html` with
    3 distinct layouts, a bottom switcher bar, and `?v=1|2|3` URL support.
  - **Mode 2 — Interactive Logic & State Sandbox:** standalone `.just/prototype/<slug>/index.html`
    with live state panel, triggers for every transition and edge case, free-play, and a guided
    walkthrough tab.
  - **Mode 3 — Algorithmic & Scientific Prototype:** focused local script inside
    `.just/prototype/<slug>/` using explicit tolerances and fixed seeds.
  - Isolated by default inside `.just/prototype/<slug>/` (excluded via `git rev-parse --git-path info/exclude`),
    or on an unmerged `prototype/<slug>` branch only after explicit confirmation, closing with
    Keep / Discard / Promote (rebuild cleanly via `just-develop`).
- **Transparent external `modern-web-guidance` consent & fallback gate:** primary home in
  `just-ux-and-ui` (inherited by `just-develop`) plus a brief check in `just-prototype` Mode 1.
  Asks once in plain language before calling any listed `modern-web-guidance` skill, naming both
  the npm tool download and Google search-query telemetry (`DISABLE_TELEMETRY=1`), and falls back
  cleanly to native Baseline HTML/CSS/JS with `Not checked: modern-web-guidance not used`.
- **Local PC isolation & consent tests** in `tests/test_roster_parity.py`, verifying zero
  hardcoded `npx` invocations, telemetry disclosure, prototype isolation, and `.git/info/exclude`
  sandboxing without touching `.gitignore`.

### Changed

- **13-skill router (`rules/AGENTS.md`):** routes throwaway explorations to `just-prototype`,
  plan challenges to `just-aim-higher`, and restores strict write/edit gating within `1,200 B`.
- **`just-aim-higher` <-> `just-develop` coupling & Senior Fast-Path:** `just-aim-higher` now
  challenges plans as well as comparisons using plain headings in chat and hands approved work to
  `just-develop` (or `just-prototype` for empirical tests); `just-develop` Step 0 keeps a
  zero-ceremony fast path for clear requests, avoids repeating questions already settled in
  `just-aim-higher`, and keeps verification local to the developer's machine.
- **`/just-setup`:** uses plain zero-jargon opening summaries, prioritizes local checks on the PC
  over adding noisy remote CI workflows, discloses `modern-web-guidance` telemetry only on web
  repos, and supports additive project-policy recording on explicit confirmation.
- **Branch close-out (`finish-branch.md`) & non-git notes (`non-git.md`):** explicitly exclude
  `prototype/<slug>` branches from merge offers and omit baseline copies for new sandbox files in
  `.just/prototype/<slug>/`.
- **Docs (`README.md`, `docs/portability.md`, `AGENTS.md`, `glossary.md`):** updated to 13 skills
  (`10` Auto, `3` Manual), `.just/prototype/` local state, local-first verification, and clear
  documentation of optional `modern-web-guidance` consent and host coexistence limits.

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

[1.3.2]: https://github.com/justpeppe/just-develop/releases/tag/v1.3.2
[1.3.1]: https://github.com/justpeppe/just-develop/releases/tag/v1.3.1
[1.3.0]: https://github.com/justpeppe/just-develop/releases/tag/v1.3.0
[1.2.0]: https://github.com/justpeppe/just-develop/releases/tag/v1.2.0
[1.1.0]: https://github.com/justpeppe/just-develop/releases/tag/v1.1.0
[1.0.0]: https://github.com/justpeppe/just-develop/releases/tag/v1.0.0
