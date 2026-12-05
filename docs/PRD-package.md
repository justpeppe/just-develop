# PRD: just-develop as an agent-ready package

Status: historical v1 draft (`2026-12-05`).

> **Note:** Superseded in part by `DECISIONS.md` #45–#47: rules moved to additive `rules/AGENTS.md` + optional `examples/personal-config/` (no `~/.agents/profile/user.md` generation), `scripts/sync-from-claude.py` was retired, and `tests/` uses standard `unittest` discovery without `leak-terms.txt` or sentence-overlap checks.

## Problem

Teams that work with coding agents end up with rules, skills and hooks scattered across tools and projects. The same topic is stated in several places, copies drift, and each client (Claude Code, Codex, Antigravity) reads a different folder. A newcomer cannot tell how to work, a senior developer does not want junior-only prose forced on them, and a lead cannot tell where a rule came from.

## Goal

One public repository that any agent can install in one command or one pasted prompt, on Windows and macOS, and that gives any developer a simple, enforced way of working: ask, decide, build in small tickets, prove it works, review, and ship or hand off cleanly.

## Users

- A developer who is new to agent-driven work (`junior` profile) and wants to be guided in plain language.
- A standard or experienced developer (`standard` / `expert` profile) who wants the same engineering discipline without tutorial prose.
- A colleague on another client (Codex, Antigravity) who needs the same method with the same names.
- The maintainer, who needs every rule to have a source and every claim a check.

## Non-goals

- No hosted service, no CI requirement; checks run locally.
- No rewrite of other people's skills: ideas are understood and rewritten in our own words, with credits.
- No machine paths, personal profiles or project secrets in the public repo.

## Solution

Hybrid package shape: a single `skills/` folder as the source of truth, lightweight per-client plugin manifests (`.claude-plugin/`, `.codex-plugin/`, `.antigravity-plugin/`) generated or maintained from it, a README with a 30-second setup, and a `just-setup` skill. Install commands use a pinned tag, and the paste-in prompt contains literal commands only, never "fetch and follow".

### Orchestration vs Handover

- **Active Orchestration** (`just-develop`, `just-review`; v2 `just-delegate`, `just-run`): parent owns completion, passes isolated ticket briefs (never full chat dumps), tracks `.just/<slug>/` state on disk, and awaits worker results.
- **Handover** (`just-handoff`): fire-and-forget transfer across sessions, clients, or developers. Writes a portable handoff file in `$TMPDIR` (never inside the repo), redacts secrets, names `Suggested next skill`, warns to re-verify `git` state, and stops immediately.

### Workspace Convention

- Medium multi-step work uses a single `.just/<slug>/plan.md` (goal, choices, verifiable phases/tasks). Large or parallel work (5+ tasks or parallel workers) adds `.just/<slug>/tasks/<NN>-<slug>.md` with `plan.md` as the index. Added to `.git/info/exclude` by `just-setup`, and archived outside the repo before final merge to `main`.

### Skills (v1 — 13 skills)

| Skill | Invocation | One job |
|---|---|---|
| `just-ask` | Model-invoked | Front door: asks what you want to do, explains the path in plain words, runs rounds of independent questions with `(Recommended)` each; includes read-only Git First-Aid |
| `just-develop` | Model-invoked | Routes Direct or Guided Plan (`.just/<slug>/plan.md` + optional `tasks/`), worker orchestration, and completion verification |
| `just-aim-higher` | Model-invoked | Prior-art survey, mature packages, and 2–3 options with outside judges before non-trivial design |
| `just-code-design` | Model-invoked | Deep modules, seams, 6-step smallest-change ladder, `shortcut:` debt markers, no vague `utils`/`helpers` files |
| `just-test-driven-development` | Model-invoked | Red-Green-Refactor on agreed seams; real tests on non-trivial invariants, no tautological or mock-only tests |
| `just-ux-and-ui` | Model-invoked | Usability and accessibility doctrine (WCAG 2.2 AA, latency limits, 4 UI states) |
| `just-debug` | Model-invoked | Deterministic red loop, minimal repro, 3–5 falsifiable hypotheses (`[DEBUG-xxxx]`), 3-fix architectural breaker |
| `just-review` | Model-invoked | Fresh-context reviewer unifying 2-axis diff review (Standards + Spec + connected callers), repo audit, and `shortcut:` debt ledger |
| `just-ship` | Model-invoked | Clean branch finish: full suite green, `.just/` archive check, risk-aware PR (`Door` & `Blast Radius`), 3-option manual git menu respecting `guardrail.py` |
| `just-setup` | User-invoked (`disable-model-invocation: true`) | Prepares a project (`.git/info/exclude` for `.just/`, pre-commit, client manifests, `~/.agents/profile/user.md`) |
| `just-handoff` | User-invoked (`disable-model-invocation: true`) | One-way transfer in `$TMPDIR` with secret redaction, staleness warning, and `Suggested next skill` |
| `just-create` | User-invoked (`disable-model-invocation: true`) | Creates `skill`, `rule`, `hook`, or `workflow` following `writing-for-agents`, `SOURCES.md`, and `tests/run.py` budgets |
| `just-retro` | User-invoked (`disable-model-invocation: true`) | Retrospective prioritizing deterministic checks (linter/pre-commit) over new rules; audits no-op rules |

Later (v2, only with evidence of use): `just-run` (parallel ticket runner in worktrees), `just-prototype`, `just-delegate` (cross-runtime external workers).

### Rules (3-layer model — superseded by `DECISIONS.md` #46; moved to `examples/personal-config/`)

1. **Core (always loaded, neutral):** `flow.md` + `shared/global.md` + lean `personal/global.md` (Scope, Commits, Code comments, Secrets, Evidence, Prior art & options, Approval gate, Questions, Shell, Freshness).
2. **User profile (`~/.agents/profile/user.md`, outside the repo):** generated at `just-setup` from presets in `profiles/` (`junior.md`, `standard.md`, `expert.md`) + language + optional personal stack/OS preferences.
3. **Project (`AGENTS.md`):** repo-specific overrides (commit scopes, test commands, stack constraints).

### Guard and hooks

A best-effort filter for destructive git commands, hook-skipping overrides and secret reads, written in a portable language (`hooks/guardrail.py`), plus git hooks as a safety net. It is a filter, not a security boundary; a sandbox is the documented way to get a boundary.

## Requirements and checks (updated in `DECISIONS.md` #47)

| Requirement | Outside judge |
|---|---|
| Every skill frontmatter is valid and within size limits | Real YAML parser test over all skills (`description <= 250 B`) |
| Skills are rewritten, not copied | Test fails on runs of identical sentences against local copies of the sources |
| Always-loaded text stays small | Byte and line ratchet test (`<= 199` lines) |
| One source per rule | Duplicate-marker and 8-word shared-run test |
| Public repo names no machine or person | Leak test |
| Every recommendation has a dated source | `SOURCES.md` check |
| Install works on both OS and three clients | Smoke install per client in a clean folder |
| Common cases are covered | Case catalog (small fix, feature, bug, refactor, review, exploration, resume, dependency update, irreversible change, parallel work, release), one replay each |

## Risks

- Hooks differ per client; Codex can fail open and Antigravity IDE may not run hooks (unverified). Mitigation: git hooks as safety net, documented limits.
- Maintenance moves to us when external skills are replaced. Mitigation: keep upstream skills installed until a rewritten one beats it on the case catalog.
- Scope creep. Mitigation: skill count, `disable-model-invocation: true` split, and byte budgets are tests.

## Phases

1. v1: `.just/` convention, 3-layer profiles, package manifests, 13 skills, checks above.
2. v2: `just-run`, `just-prototype`, `just-delegate`, only if the case catalog shows a gap.
3. Later: optional UI layers such as `cryptosecco/orca-regia-plugin` as a control room for bots and decision queues, documented as recipes.

## Open questions

- Exact install command and hook behavior for Antigravity on macOS (`obra/superpowers` `.antigravity-plugin/plugin.json` provides a verified manifest precedent; runtime hook behavior still unverified).
- Where transcripts live for Codex and Antigravity (needed by `just-retro`; unverified).
- Whether to keep upstream skills installed after v1 (decide with the case catalog).

## Credits

Ideas studied from `mattpocock/skills`, `obra/superpowers`, `DietrichGebert/ponytail`, `stablyai/orca`, and `cryptosecco/orca-regia-plugin`, all under permissive licenses; see `SOURCES.md` and third-party notices.
