---
name: just-develop
description: "Use when asked to build, add, change, extend or refactor beyond a tiny edit, repeat a feature elsewhere, plan, or spike (including UI spikes)."
---

# just-develop

Lean orchestrator. Inspect the codebase first, then pick one track.

## Step 1: Triage
- **Track 1, Spike:** throwaway exploration (code or UI) in `.just/playground/<slug>/` or a `spike/<slug>` branch. Skips `just-tdd` and `just-ux-and-ui`. End with a keep-vs-discard summary.
- **Track 2, Direct:** clear change of at most 2 slices, reversible, with in-repo precedent. Propose a 5-line chat plan, get approval, implement with `Call the Skill tool with "just-code-design"` (plus `just-tdd` for behavioral logic), then follow `references/finish-branch.md`.
- **Track 3, Guided Plan:** 3+ slices, a novel approach, or a cross-module refactor. If design choices remain, `Call the Skill tool with "just-aim-higher"`. Define E2E verifiability and boundaries, then write `.just/<slug>/plan.md`. Add `.just/<slug>/tasks/<NN>-<slug>.md` only for 5+ tasks; max 8 tasks per plan, chain larger work. Each task declares `[ ]`, `Depends on`, `Review: quick | standard` (`standard` is mandatory for data/migrations, security or shared state, external I/O, test changes), `Reversible: yes | no`, and `Verify: <real command>`.
- **Track 4, Critical / One-Way (`Reversible: no`):** read `references/one-way-migration.md` and plan Expand->Migrate->Contract slices before coding.

Before the first write inside `.just/`, ensure `.just/` appears once in the file printed by `git rev-parse --git-path info/exclude`. Never commit `.just/`; never edit `.gitignore`.

## Step 2: Cold Plan Review / Goldfish gate (Tracks 3 and 4)
Draft the plan with zero implementation code, then run the fresh-context review in `references/goldfish-review.md` before asking the user to approve.

## Step 3: Execute and close
Start every subagent with a fresh context window; pass only an isolated task block and exact file paths.
- Dispatch one isolated slice worker per task: task block, exact file paths, verify command. It returns changed files, `commit: <short-sha>`, exact verify output, and open questions.
- Run sequentially by default. Parallelize only per `references/worktree-parallel.md`.
- Per slice, call `just-code-design`, `just-tdd` (non-Spike logic), and `just-ux-and-ui` (production UI), each by its own `Call the Skill tool with "<name>"`.
- Commit each verified task locally and record `commit: <short-sha>` in `plan.md`. After `/compact` or reset, re-read `plan.md` and `git log --oneline -n 10`; if the plan changed externally, ask the user to re-confirm.
- For `Review: standard` tasks, `Call the Skill tool with "just-code-review"`.
- Finish with `references/finish-branch.md`.

Terms: `references/glossary.md`.

## Done when
All tasks pass `Verify`, review blockers are resolved, and `references/finish-branch.md` completes.
