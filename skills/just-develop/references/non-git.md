# Working without git

## Detect
Run `git rev-parse --is-inside-work-tree`. Tell apart:
- **Not a repository:** use this file.
- **git not installed:** use this file; do not offer `git init`.
- **Dubious ownership or any other git error:** the folder may well be a repository. Report the message and stop; do not treat it as non-git or change git config yourself.

Never run `git init` in a home directory.

## Offer `git init` once
Ask once, inside the plan or approval message, before the first build write, in plain words (it lets us undo and compare). Record a "no" in `plan.md` and do not ask again. Never run it without an explicit yes.

Right after `git init`, and before any `git add`, add `.just/` once to the file printed by `git rev-parse --git-path info/exclude`.

## Substitutes
| git gives | Without it |
| --- | --- |
| Diff and rollback | Before editing an existing file, copy it to `baseline/` in the plan folder (`.just/plans/<slug>/`) keeping its relative path |
| Untracked list | List every new file in `plan.md` or the chat plan |
| `commit: <sha>` | `done` plus the exact verify output |
| `git diff` review | Compare each baseline copy with the current file, plus the new-file list |

Run slices sequentially: no worktrees. Keep baselines until the user accepts the result. New throwaway files in `.just/prototype/<slug>/` need no baseline copies.

## Repository with no commit yet
`git rev-parse --verify -q HEAD` failing means an unborn `HEAD`: do not run `git diff HEAD`, `git log`, or switch to a base branch. Use `git status --porcelain` and `git diff --cached`.
