# Architectural Decisions

Key design choices for `just-develop`. Historical v1/v2 decisions are summarized first, followed by current v3 decisions.

## Historical Summary (v1 and v2, Nov 2026 — superseded by #39)

| IDs | Period | Summary & Status |
|---|---|---|
| #1–#14 | 2026-11-08 | Initial v1 structure extracted from `agents-config-repo`: separate stack-specific repo (#2, #31), Matt Pocock + Superpowers ticket base (#7), agent-driven `SETUP.md` (#11), Mintlify `docs/` (#10, superseded by #39). |
| #15–#30 | 2026-11-08..10 | File-and-symbol citations (#30), Antigravity `config/rules/` budget guard (#16), non-destructive sync (#17), `commit-msg` hook (#25), retired `i-have-adhd` (#22) and `write-docs` (#27), linked `skills/` (#28), `contrarian` premortem (#29, superseded by #39). |
| #31–#38 | 2026-11-16..17 | Split public `just-develop` from local stack repos (#31); v2/v2.1 `flow.md` + `implement-ticket` + `Review: triple` + `background_checker.py`/`session_check.py` + `extract-repo-retro.py` (#32–#38, superseded by #39). |

## 39. Minimal v3 Agentic Flow, Unified Python Guardrail, and English Repository

**Date:** 2026-11-23

**Choice:** Refactor `just-develop` into an international English, minimal v3 layer (20 tracked files):
1. Replace manual multi-chat ticket orchestration (`implement-ticket`, `junior-deep-docs`, `contrarian`, 5-tier model tables) with two risk/uncertainty tracks (`Direct` vs `Spec`, exposed via [`flow.md`](flow.md) and [`skills/just-develop/SKILL.md`](skills/just-develop/SKILL.md)), a dedicated manual [`skills/just-develop-setup/SKILL.md`](skills/just-develop-setup/SKILL.md) skill (`disable-model-invocation: true`, `.git/info/exclude` local-by-default, interactive `.scratch/`/`docs/` non-destructive audit, stack-aware LF `pre-commit` with Matt Pocock's `bytes/4 <= 5000` new-file cap, and end-to-end verifiability prompts), two model tiers (`Brain` / `Hands`), one unified Senior Gate on `spec.md`, Matt Pocock-compatible vertical behavioral tickets (`Status`, `Blocked by`, `Review: quick | standard`, `What to build`, `Acceptance criteria`, without brittle hardcoded `Files:` or `Shared resource:` headers), repository-level serial-vs-parallel execution and a global default local tracker convention in [`flow.md`](flow.md), autonomous local feature-branch checkpoints, a Circuit Breaker for disproven assumptions or UI checkpoints, and at most one fresh-context verifier capped at 2 blocker-only fix rounds.
2. Consolidate all `PreToolUse` security checks (Claude + Antigravity, dangerous git + secrets + `.jsonl > 100 KB`) into one Python script [`hooks/guardrail.py`](hooks/guardrail.py) (migrating client configs directly and removing all legacy JS/Python shims once sibling stack repo tests switched to `guardrail.py`).
3. Drop `background_checker.py`, `session_check.py`, `check-updates.py`, `extract-repo-retro.py`, `post-checkout`, `post-rewrite`, `mcp.json`, Mintlify/GitBook dual docs (`docs/`), `GUIDE.md`, `GLOSSARY.md`, `SETUP-REPO.md`, and closed `.scratch/` artifacts from `HEAD` (history remains in Git).
4. Remove the Italian-reply preference from [`personal/global.md`](personal/global.md) and adopt English repository-wide using `writing-for-agents` (`SKILL.md`, `SKILL-MECHANICS.md`) principles (positive framing, leading words, progressive disclosure, binary completion criteria).

**Why:** Native client engines (`/swarm`, Plan/Execute, Claude Agent Teams) now handle subagent coordination and model routing directly; duplicating orchestration, JS+Python parsers, dual doc formats, and 8h/24h background polling created heavy token, latency, and maintenance overhead while making the user the manual HITL bottleneck.

| Pros | Cons |
|---|---|
| Removes ~60% of tracked files, ~380 lines of JS/Python guardrail duplication, and manual multi-chat handoffs | Drops built-in transcript retro extraction and 8h/24h cross-PC background update digests |
| Cuts `tests/run.py` pre-commit runtime via in-process guardrail testing while adding `guardrail.py` cold-start speedups (~2.5x faster than Node on Windows) | Requires one-time client config update (`settings.json` / `hooks.json`) to point directly to `hooks/guardrail.py` |
| Clear two-track routing + single Senior Gate + capped verifier prevents infinite review loops and wasted ceremony | Autonomous ticket commits on feature branches require reviewing the branch diff before merging to `main` |

**Sources:** Repository audit via `/swarm` (`2026-11-23`); Anthropic, *Building Effective Agents* (`anthropic.com`, read `2026-11-23`) and *Effective Context Engineering for AI Agents* (`anthropic.com`, read `2026-11-23`); Birgitta Böckeler, *Context Engineering for Coding Agents* (`martinfowler.com`, Feb 2026, read `2026-11-23`); Matt Pocock, *Ralph / Feedback Loops* (`aihero.dev`, read `2026-11-23`); `writing-for-agents` (`SKILL.md`, `SKILL-MECHANICS.md`, read `2026-11-23`).

## 40. Fresh-Context Pre-Audit and Judge Integrity Outside Spec Gates

**Date:** 2026-12-02

**Choice:** Strengthen [`flow.md`](flow.md) (single source of truth) and [`skills/just-develop/SKILL.md`](skills/just-develop/SKILL.md) with three minimal additions while reconciling [`personal/global.md`](personal/global.md) with Antigravity's local mirror:
1. Reframe **Backpressure** and **Verification** around an **independent judge** and **Judge integrity**, requiring strict checks and Circuit-breaker pauses rather than weakening assertions or thresholds during retries.
2. Add **Fresh-context audit** to [`flow.md`](flow.md) targeting two distinct branches outside Spec-track gates: read-only fresh-context `Brain` subagent verification before stateful/data operations (splits, migrations, ingests, post-Gate-2 runs) and before committing multi-step Direct edits touching tests, thresholds, or shared state.
3. Define explicit mandatory `Review: standard` risk categories in [`skills/just-develop/SKILL.md`](skills/just-develop/SKILL.md) Step 4 and reference `flow.md` in Step 5 without duplicating rules.

**Why:** Long sessions with accumulated context drift toward confirmation bias, missed operational traps (dataset splits, read-only mounts, timezone boundaries), and vacuous tests, especially on Direct-track or post-Gate-2 operational steps where Spec-track gates do not fire. Breaking premature completion requires a real context boundary (`writing-for-agents`), scoped strictly to high-leverage branches to avoid latency overhead on trivial edits.

| Pros | Cons |
|---|---|
| Closes the Direct-track and post-Gate-2 operational blind spot without duplicating Spec-track Senior Gate / `Review: standard` | Consumes ~315 B of `flow.md`'s 3,000 B budget, leaving ~115 B headroom for future additions |
| Prevents vacuous tests and silent assertion/threshold relaxation via explicit Judge integrity framing | Adds one read-only subagent turn before stateful/data ops or risky multi-step Direct commits |
| Reconciles `personal/global.md` so `scripts/sync-from-claude.py` preserves local Clarity, Web panels, and Freshness rules | Requires keeping `personal/global.md` within the 8,000 B always-loaded total budget |

**Sources:** Observed multi-ticket ML/data session retrospective (`2026-12-02`); `writing-for-agents` (`SKILL.md`, `SKILL-MECHANICS.md`, read `2026-12-02`); `retro` (`SKILL.md`, read `2026-12-02`).

## 41. Flow Versioning with Changesets

**Date:** 2026-12-04

**Choice:** Give the flow a readable version, kept in a private `package.json` and managed by Changesets (`privatePackages` with `version` and `tag` true, `commit` false, base branch `main`).
1. The version goes up only when behavior changes, meaning a new entry in this file. A text fix does not bump.
2. `npm run changeset` records a note, `npm run version` bumps and writes `CHANGELOG.md`, `npm run release-tag` runs `changeset git-tag` and creates one annotated tag `vX.Y.Z`.
3. `scripts/check-version.mjs` (`npm run check-version`) exits 1 when the version file and the latest annotated `v*` tag disagree.
4. Fallback if Changesets proves too heavy: commitizen, or a hand-kept Keep a Changelog file with manual annotated tags (no Node needed).

**Why:** Projects need a number to compare against, and tags must never move once pinned. The owner chose Changesets; the Node 22.11+ cost applies only to the machine that runs these commands.

| Pros | Cons |
|---|---|
| One tool for note, bump, changelog, and tag | Adds Node and a lockfile to a Python repo |
| Check script catches a forgotten bump or tag | Release commands are manual steps |

**Sources:** `@changesets/cli` 3.1.0 (`npm`, installed `2026-12-04`); `changeset git-tag` run on a temp copy (`measured`, `2026-12-04`).

## 42. Flow v4: Net Reduction, One Source per Rule, Binary Routing

**Date:** 2026-12-04

**Choice:** Rewrite the always-loaded rules after `writing-for-agents` and ship them as v4.0.0.
1. Route by three yes/no questions (no precedent or new architecture/algorithm/UX/storage/protocol, >= 3 slices, irreversible effect): any yes means Spec, all no means Direct.
2. Write the prior-art rule once, in `shared/global.md`, with a named outside judge (an executable check); other files point to it by rule name. Write the commit format once there too; a repo `AGENTS.md` may extend or replace the default (this repo adds scopes). Markers are case-insensitive; options count is 3, or 2 when no third is viable.
3. Add one-line pointers to `~/.agents/profile/junior.md` and `~/.agents/profile/rule-intake.md` (read when they exist) and the cost lines: `model:` on every dispatch, one ticket per session, "green" means the whole suite, always-on rules under 200 lines.
4. Move the tracker convention, the Spec-track checkpoint commit, and the ticket `Reversible` header to `skills/just-develop/SKILL.md`; worker and verifier reports end with "Open questions and assumptions".
5. `tests/run.py` fails on a rule marker found in more than one agent-facing file, on a dangling `.md` or rule-name pointer, above 199 always-loaded lines, and above the v4 byte ratchet (flow.md 2778 B, total 7537 B); the 3000 B and 8000 B budgets stay.

**Why:** The same rule was written in several places and drifted (commit format, prior-art rule, serial-versus-parallel, a pointer to a missing `shared.md`). Every always-loaded byte costs on every turn.

| Pros | Cons |
|---|---|
| Fewer always-loaded bytes (7537 B to 7404 B) with more rules covered | The ratchet forces a trade (move text to a skill) for every future always-on rule |
| One edit changes one rule; tests fail on a second copy or a dangling pointer | Pointers by rule name need the pointed file to be loaded too |

**Sources:** Experts research and Pocock prompt review (Design System `docs/research`, `2026-12-04`); `writing-for-agents` (`SKILL.md`, read `2026-12-04`); Anthropic costs page via the experts research (`standard`).

## 43. Guardrail Is a Best-Effort Filter (`2026-12-04`)

**Choice:** extend `hooks/guardrail.py` with a git-option tokenizer and more deny rules (option A), and document it as best-effort, cross-platform (Python, Windows and macOS).

| Pros | Cons |
|---|---|
| Closes 13 of 25 audit bypasses, runs the same on Windows and macOS | Still a filter: an unusual interpreter call can bypass it |

**Judge:** seeded `CMD_DENY` and `CMD_ALLOW` lists in `tests/run.py` (the audit commands must be denied, normal git must pass). **Alternatives:** native `permissions.deny` rules (same pattern limit, per-user settings); a sandbox (macOS native, Windows via WSL2; the only real boundary, left as an opt-in). **Sources:** Anthropic, *Configure permissions* and *Sandboxing* (read by the audit, `2026-12-04`); standards audit finding 1 (`measured`).

## 44. Package v4 Architecture: 13 Skills, `.just/` Workspace, 3-Layer Profiles (`2026-12-05`)

**Choice:** Structure the cross-agent `just-develop` package around:
1. **13 v1 skills** (`just-ask`, `just-develop`, `just-aim-higher`, `just-code-design`, `just-test-driven-development`, `just-ux-and-ui`, `just-debug`, `just-review`, `just-ship`, plus `disable-model-invocation: true` for `just-setup`, `just-handoff`, `just-create`, `just-retro`), folding completion verification (`just-verify` Iron Law) into `just-develop`/`just-ship`, read-only Git First-Aid and plain-language explanations into `just-ask`, and deferring `just-run`, `just-prototype`, `just-delegate` to v2.
2. **Orchestration vs Handover split:** active orchestration stays parent-owned with isolated briefs and `.just/<slug>/` state; `just-handoff` is strictly fire-and-forget in `$TMPDIR` with secret redaction and immediate stop.
3. **`.just/` workspace convention** (replacing `.scratch/`) for active specs/tickets, excluded via `.git/info/exclude` and archived before merge to `main`.
4. **3-layer rule/profile split:** neutral always-loaded core (`flow.md`, `shared/global.md`, lean `personal/global.md`), user-selected profile (`~/.agents/profile/user.md` generated by `just-setup` from `profiles/{junior,standard,expert}.md`), and repo `AGENTS.md`.
5. **Hybrid package shape:** `skills/` as single source of truth with per-client plugin manifests (`.claude-plugin/`, `.codex-plugin/`, `.antigravity-plugin/`).

| Pros | Cons |
|---|---|
| Sharp Orchestration/Handover boundary prevents duplicate parallel workers and context dumps | Requires migrating `.scratch/` references and renaming `just-develop-setup`, `ui-ux-doctrine`, `aim-higher` |
| Separating `profiles/` keeps senior/expert users free of junior-only prose and saves always-loaded bytes | Requires `just-setup` to generate `~/.agents/profile/user.md` once per user |
| `disable-model-invocation: true` on 4 manual skills keeps always-loaded skill descriptors compact | Users must invoke manual skills explicitly or follow `just-ask` prompts |

**Sources:** `mattpocock/skills`, `obra/superpowers`, `DietrichGebert/ponytail`, `stablyai/orca`, `cryptosecco/orca-regia-plugin` (local clones audited `2026-12-05`); fresh-context `Flow Integration Architect` subagent review (`2026-12-05`).

## 45. Progressive `.just/<slug>/plan.md` (+ `tasks/`) and Standard Plugin Delivery (`2026-12-05`)

**Choice:** Replace the `spec.md` + `issues/` + `Senior Gate` / `Gate 1` / `Gate 2` ceremony with a unified, progressive `.just/<slug>/plan.md` model (+ `.just/<slug>/tasks/<NN>-<slug>.md` only for large/parallel 5+ task work), and align plugin packaging strictly to official client standards (`docs/standards.md`: `rules/AGENTS.md` for Antigravity, `hooks/hooks.json` for Claude Code, optional `sync-from-claude.py`).

| Pros | Cons |
|---|---|
| Eliminates Matt Pocock `spec.md`/`issues/` bloat for medium tasks while preserving isolated task files for parallel workers | Requires updating `just-develop`, `just-review`, `just-handoff`, and `PRD-package.md` |
| Standard `rules/AGENTS.md` and `hooks/hooks.json` work out-of-the-box via plugin install without custom Mac-only bridges | Contributors using dual local clients without plugins must run `scripts/sync-from-claude.py` manually |

**Sources:** Official Agent Skills (`agentskills.io`), Claude Code (`code.claude.com/docs`), OpenAI Codex (`developers.openai.com/codex`), and Antigravity (`agy-customizations`) docs (`Verified: 2026-12-05`, recorded in `docs/standards.md`).

## 46. Pure Additive Plugin: Move Personal Rules and Profiles to `examples/personal-config/` (`2026-12-05`)

**Choice:** Make `just-develop` a strictly additive, non-invasive plugin by moving `flow.md`, `shared/global.md`, `personal/global.md`, and `profiles/` into `examples/personal-config/` as an optional reference (for users who want a separate personal config repo like `just-agents-config`), keeping `rules/AGENTS.md` as the sole plugin rule entry point, and removing the hardcoded "confirm before committing" gate from `flow.md` and `just-develop`.

| Pros | Cons |
|---|---|
| Zero conflict with teammates' existing `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or personal preferences | Users who want personal global rules must copy or adapt `examples/personal-config/` into their own repo |
| `just-develop` skills work standalone without custom `~/.agents/profile/user.md` setup | Splits personal rule-history tracking into a separate user-owned repo |

**Sources:** `docs/standards.md` Section 3 audit (`2026-12-05`); user architecture review (`2026-12-05`).

## 47. Clean-Slate Guardrail & Test Suite Rewrite, Multi-Client Hook Wiring (`2026-12-05`)

**Choice:**
1. Rewrite [`hooks/guardrail.py`](hooks/guardrail.py) from scratch around dataclasses (`HookRequest`, `SimpleCommand`, `GitInvocation`, `ToolSpec`), a single quote-aware shell tokenizer with recursive wrapper unwrapping (`depth <= 4`), a single `parse_git_invocation` parser, and a declarative `ToolSpec` registry (`C901 <= 12` per function, `-I`-safe single stdlib file). Fixes 4 audit bypasses (`>` redirect to secrets, quoted `;` splitting in `bash -c`, nested shell wrappers, `findstr` Unix paths) and `Grep(glob="!*.env")` false positives.
2. Replace the 846-line custom test runner with standard `unittest` discovery ([`tests/run.py`](tests/run.py) shim + `tests/test_guardrail.py`, `tests/test_package.py`, `tests/test_repo_invariants.py`), retiring legacy `leak-terms.txt` / `scan_leaks` and dead v2/v3/v4 scaffolding (and confirming `#45`'s `scripts/sync-from-claude.py` reference is retired).
3. Wire all three clients cleanly: root [`hooks.json`](hooks.json) (Antigravity native discovery), expanded [`hooks/hooks.json`](hooks/hooks.json) (Claude Code), and [`hooks/hooks-codex.json`](hooks/hooks-codex.json) (Codex), plus [`scripts/sync-manifest-versions.mjs`](scripts/sync-manifest-versions.mjs) for Changesets.

| Pros | Cons |
|---|---|
| Cuts `guardrail.py` complexity from `C901 = 77` to `<= 12` and closes 4 real bypasses | Changes internal helper names inside `guardrail.py` (public hook/CLI API preserved) |
| Standard `unittest` output (`-v`, tracebacks, `-k`) and `ruff` `C901 <= 12` enforcement in pre-commit/CI | Drops local `leak-terms.txt` string-obfuscation checks in favor of git hygiene |

**Sources:** Internal senior code-quality & standards audit (`2026-12-05`); Antigravity `agy-customizations/docs/{hooks,plugins}.md`, Claude Code `code.claude.com/docs`, OpenAI Codex `developers.openai.com/codex` (`Verified: 2026-12-05`).

## 48. Agent-Managed `.just/archive/` and `just-research` Skill (`2026-12-05`)

**Choice:**
1. Replace manual `.just/<slug>/` removal reminders with an agent-managed close step in [`skills/just-develop/SKILL.md`](skills/just-develop/SKILL.md) and [`skills/just-ship/SKILL.md`](skills/just-ship/SKILL.md): ask the user if everything works as expected, then move finished plans into `.just/archive/<YYYY-MM-DD>-<slug>/` (local/gitignored, reopenable by moving back to `.just/<slug>/`).
2. Add [`skills/just-research/SKILL.md`](skills/just-research/SKILL.md) (bringing v1 to 14 skills) to delegate standalone primary-source research to a fresh-context background subagent, saving into the repo's existing research folder if present or `.just/research/<YYYY-MM-DD>-<slug>.md` otherwise.

| Pros | Cons |
|---|---|
| Preserves finished plans locally in `.just/archive/` for quick reopen without polluting git history | Archived plans live only on the local machine unless copied out |
| Separates open-ended primary-source research (`just-research`) from design option generation (`just-aim-higher`) | Adds one more auto-invoked skill descriptor (~143 B) |

**Sources:** `mattpocock/skills` (`research`), `just-develop` workflow review (`2026-12-05`).

