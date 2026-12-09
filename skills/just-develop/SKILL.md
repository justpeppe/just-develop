---
name: just-develop
description: "Use when asked to build, add or change behavior or files, extend or refactor, repeat a feature elsewhere, or plan."
---

# just-develop

Lean orchestrator. Locate what the change touches (delegate exploration per `references/delegation.md`), then pick one track.

**Talking to the user:** plain language at their level; run slices silently between stops. This rule covers chat only: plans and worker reports keep exact fields.

## Step 0 — Preflight (also when invoked directly)
Load only what applies, one `Call the Skill tool with "<name>"` each, then return here. Skip anything already resolved; a clear, well-specified request skips all four (zero ceremony before coding).
- Outcome or a user decision unclear, any part destructive, irreversible, or unspecified, or building something new from scratch without settled decisions: `just-ask`. Do no part of the request until it returns; an empty or missing answer is not a yes.
- The change starts from broken behavior: `just-debug`.
- Open design choice or explicit request to challenge or improve an idea or plan (skip if already settled, including when `just-aim-higher` just ran; exempt throwaway prototypes): `just-aim-higher`.
- External API, spec, or version facts missing: `just-research`.
- **First run in this project:** if neither `.just/setup.md` nor an `<!-- agent-conventions:start -->` marker in `AGENTS.md` or `CLAUDE.md` exists, add 2-3 calm, plain lines to your first message: `/just-setup` is a read-only check of this project (tests, lint, agent files) that suggests at most 6 fixes and changes nothing unless the user says yes to each; they can type it now or skip it. Never run it yourself and never wait for this answer (it rides along with any approval stop). Then write `.just/setup.md` with the date and the answer, if any, so it is offered only once.

If this is not a git working tree, or git fails, follow `references/non-git.md` before writing anything.

## Step 1 — Triage
No existing files to follow (empty folder or greenfield project): always Track 3 (or Track 1 if asked for a throwaway prototype), never Track 2.
- **Track 1, Prototype:** throwaway UI variants, interactive state sandboxes, or algorithm spikes: `Call the Skill tool with "just-prototype"` (isolates work in `.just/prototype/<slug>/` or an explicit-yes `prototype/<slug>` branch and skips `just-tdd`, `just-ux-and-ui`, and `just-code-design`).
- **Track 2, Direct:** clear change of at most 2 slices, reversible, with a *sound* in-repo precedent (judged, not merely present). Give a short chat plan. Proceed without an approval stop only when the request is explicit and the change is reversible and recoverable; stop for approval when scope is inferred, when editing existing files outside git without a baseline, or when uncommitted user changes overlap. Then run Step 3's slice skills and finish with `references/finish-branch.md`, which reviews the actual diff.
- **Track 3, Guided Plan:** 3+ slices, a novel approach (including new work with no sound precedent, such as an empty folder), or a cross-module refactor. Define E2E verifiability and boundaries, then write `.just/plans/<slug>/plan.md` (the plan folder; if an older `.just/<slug>/plan.md` exists, keep using that folder). Add `tasks/<NN>-<slug>.md` in the plan folder only for 5+ tasks; max 8 tasks per plan, chain larger work. Each task declares `[ ]`, `Depends on`, `Review: quick | standard`, `Reversible: yes | no`, and `Verify: <real command>`. `standard` is mandatory for data/migrations, security, shared state, external I/O, or changes that weaken or delete existing tests; new TDD tests alone do not trigger it.
- **Track 4, Critical / One-Way (`Reversible: no`):** read `references/one-way-migration.md` and plan Expand->Migrate->Contract slices before coding.

Inside a git repo, before the first write inside `.just/`, ensure `.just/` appears once in the file printed by `git rev-parse --git-path info/exclude`. Never commit `.just/`; never edit `.gitignore`.

## Step 2 — Cold Plan Review / Goldfish gate (Tracks 3 and 4)
Draft the plan with zero implementation code, then run the fresh-context review in `references/goldfish-review.md`.

**Hard stop after the gate.** Present, in plain language: what will be built; 1-3 `input -> result` examples (once approved they are the `just-tdd` Source of truth); irreversible risks; known gaps. Wait for approval. `ok` may accept ordinary defaults, never deleting data or files, spending money, publishing or sending, an irreversible Contract step, or discarding changes: name each and get an explicit yes.

## Git consent
Plan approval authorizes a working branch and task-scoped local commits: `git add` only the task's declared files, never sweeping in the user's uncommitted work. A Track 2 change that skipped the approval stop stays uncommitted: offer the commit in the closing message. Each of these needs its own explicit confirmation: `git init`, merge, push, branch or worktree deletion, history rewrite, discard.

## Step 3 — Execute and close
Start every subagent with a fresh context window; pass only an isolated task block and exact file paths.
- Dispatch per `references/delegation.md`: in Tracks 3-4 every plan task goes to a fresh worker, one at a time, with task block, exact file paths, and verify command; having read the files is not a reason to do a task inline. It returns changed files, `commit: <short-sha>`, exact verify output, and open questions. Declare each worker's model tier by role (Fast, Execution, Strong). Calls to tools only the coordinator can reach (MCP, browser, approvals) stay here.
- Run sequentially by default; shared resources (build dir, IDE, ports, databases) are always serial. Parallelize only per `references/worktree-parallel.md`.
- Per slice, call `just-code-design`, `just-tdd` (non-Prototype logic), and `just-ux-and-ui` (production UI), each by its own `Call the Skill tool with "<name>"`.
- Run verification locally on the developer's machine; do not add remote CI workflows unless explicitly asked.
- For non-trivial math, byte/unit counts, dates/timezones, regexes, or benchmarks, run a short read-only script per `references/compute-with-scripts.md` instead of guessing; if execution is blocked, report `Not checked: not computed — <reason>`.
- **Judge integrity:** never weaken, skip, or delete a test, check, or threshold to get a pass.
- **Backpressure:** do not start the next slice until this one is green. Green = full suite passes, or, when it already failed before the change, no new failures against that recorded baseline.
- **Circuit breaker:** stop and ask when a plan assumption is disproved, a retry cap is hit, or UI needs the user's sign-off.
- When Git consent covers it, commit each verified task locally and record `commit: <short-sha>` in `plan.md`. After `/compact` or reset, re-read `plan.md` and `git log --oneline -n 10`; if the plan changed externally, ask the user to re-confirm.
- For `Review: standard` tasks, the coordinator calls `Call the Skill tool with "just-code-review"`; its cold reviewers are the verifier. `Review: quick`: rerun Verify and spot-check one claim. At most 2 fix rounds, then escalate to the user.
- Finish with `references/finish-branch.md`.

Terms: `references/glossary.md`.

## Done when
Delegated Track 1 finishes inside `just-prototype`. Otherwise, all tasks pass `Verify` locally, review blockers are resolved, and `references/finish-branch.md` completes.
