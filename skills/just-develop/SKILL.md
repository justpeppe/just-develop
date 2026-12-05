---
name: just-develop
description: Use when planning, implementing, or orchestrating a code change, feature, refactor, or multi-step task (/just-develop or /plan).
---

# just-develop

Invoke sibling `just-*` skills by name as needed.

## 1. Check what exists, then pick the track

For any feature or non-trivial change (skip this for obvious, small local fixes), pause before planning or coding to check:
1. Does it already exist in the repo, and is it well-built or should it be replaced instead of layered on?
2. What official standards, mature libraries, or repo rules apply?
3. What open questions need the user's answer first?

Route by three yes/no questions (any yes means Guided Plan; all no means Direct track):
1. Does the approach lack an in-repo precedent or verified source, or add/change an architecture, algorithm, UX flow, storage engine, or protocol?
2. Does it need >= 3 vertical slices?
3. Is any effect irreversible (survives `git revert`: data, migrations, external systems)?

- If all three are no (Direct track), propose a 5-line plan, get approval, apply `just-code-design` and `just-test-driven-development` where relevant, run the full project suite, and finish with `just-ship` (commit only if the user or repo conventions call for it, without adding extra confirmation gates).
- If any is yes (Guided Plan track), confirm with the user and continue to Step 2.

## 2. Clarify, check prior art, and draft `.just/<slug>/plan.md`

When question 1 is yes or technical uncertainty remains, run `just-aim-higher` first (skip only if the user writes `skip`).

Ask focused clarifying questions until requirements and verification boundaries are clear, check any nested `AGENTS.md`/`CLAUDE.md` in touched paths, and answer *"How do we make this autonomously verifiable E2E?"*. For `Reversible: no` (`One-Way Door`) changes, plan **Expand → Migrate → Contract** slices before coding. Then write `.just/<slug>/plan.md` containing:
- Goal: 2–3 lines on what works when done.
- Decisions: non-trivial choices with cited primary sources (`Prior art` URLs, PEPs/RFCs, or official style guides; omit if none).
- Out of scope: what stays untouched.
- Phases / Tasks (`T1`, `T2`, ...): each with `[ ]`, `Depends on: <T.. | None>`, `Review: quick | standard` (`standard` for data/splits, migrations, external I/O, security/shared state, or test/metric changes), `Reversible: yes | no`, and `Verify: <real command or E2E check>`.

For medium work (2–4 steps, single session), keep everything inside `.just/<slug>/plan.md`. For large or parallel work (5+ steps or parallel workers), split each task into `.just/<slug>/tasks/<NN>-<slug>.md` with the same headers and keep `plan.md` as the index.

## 3. Plan review (for complex or risky plans)

Before executing a multi-phase or risky plan, launch one fresh-context subagent on a strong/reasoning model to read `.just/<slug>/plan.md` (and `tasks/` if present) against the codebase read-only. Have it report up to 5 verified findings: vague goals, contradictions with real code, shared-state races, weak checks, or ungrounded custom designs. Resolve confirmed findings with the user, then get one approval on `.just/<slug>/plan.md` before coding.

## 4. Execute and verify

Work through ready tasks using `just-code-design` and `just-test-driven-development`:
- Run one fresh execution worker per task (strong/reasoning model for design/review, fast model for read-only checks, execution model for coding; set `model:` on every dispatch). Run serially on shared build/test resources; before parallelizing in `git worktree`s, verify zero file overlap, then integrate verified commits via `git cherry-pick <sha>` and remove the worktree.
- **Orchestrator ↔ subagent token economy:** pass each worker only its task block and exact file paths (never full chat history or pasted file contents), and require terse structured replies (changed files, `commit: <short-sha>`, exact verify output, `Open questions and assumptions`).
- Commit each verified task locally on the active branch and check off completed tasks in `plan.md` (and `tasks/<NN>-<slug>.md` if split) with `commit: <short-sha>` so any step can be inspected or reverted later.
- After `/compact` or session reset, re-read `.just/<slug>/plan.md` and `git log --oneline -n 10` before continuing. Never mark timed-out, failed, or `unverifiable` workers complete or retry blindly.
- `Review: quick` runs build, tests, and diff self-check; `Review: standard` runs `just-review` (strong/reasoning model, max 2 blocker fix rounds). Run a read-only strong/reasoning audit before stateful/data ops or risky multi-step Direct commits.
- Check modified UI against `just-ux-and-ui`.
- Never claim completion without running the full suite in this turn and reading exit code `0`.

Summarize the changes and print exact passing commands. Ask the user if everything works as expected; on confirmation, archive `.just/<slug>/` into `.just/archive/<YYYY-MM-DD>-<slug>/` (reopenable anytime by moving it back to `.just/<slug>/`), then hand off to `just-ship`.
