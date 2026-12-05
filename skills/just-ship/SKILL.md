---
name: just-ship
description: Use when finishing a feature branch, preparing a PR, or checking release readiness.
---

# just-ship

Close a feature branch without bypassing hooks, `guardrail.py`, or user control over `main` and remote pushes.

1. Run the repo's full test, build, and lint commands in this turn (`exit 0` required).
2. Confirm `HEAD` was reviewed when `Review: standard` applies or multi-step edits touched shared state.
3. Check `.just/` for any unarchived `<slug>/` folder (ignoring `archive/` and `research/`); ask the user if everything works as expected, and on confirmation move finished `.just/<slug>/` folders into `.just/archive/<YYYY-MM-DD>-<slug>/` (reopenable by moving back to `.just/<slug>/`).
4. Draft a short PR note (write to a temp file for `gh pr create --body-file`, never heredocs) covering: Summary (1 to 3 bullets), Evidence (before/after behavior and exact commands run), and Risk (`Door: two-way | one-way`, `Blast radius: <scope>`). If `Door: one-way`, suggest splitting into two stacked PRs (reversible expand first, irreversible switch and cleanup second).

Never run `git push`, `git merge`, `git checkout`, `git branch -D`, or `--no-verify`. Present three options with exact copy-paste commands (chained with `&&` so failures stop) for the user:
1. Open a Pull Request (default): `git push -u origin HEAD && gh pr create --body-file <file>`.
2. Merge locally: switch to `main`, `git merge --no-ff --no-edit <branch>`, and delete the feature branch.
3. Keep the branch local as-is.
