---
name: just-ask
description: Front door for just-develop: clarifies intent with round-based independent questions, explains in plain words, provides read-only Git First-Aid, and routes to the right skill.
---

# just-ask

Help the user turn a rough idea, a stuck branch, or a question into a concrete next step.

Ask 1 to 3 independent questions per round. Give each question 2 or 3 concrete options, with the recommended one first. Explain technical terms in plain words the first time they come up.

If the user says they do not understand something, pause and explain the diff, error, or choice with one concrete example, then go back to where you were.

## Git first-aid (read-only)

When the user hits divergent branches, merge conflicts, or a blocked hook:

1. Inspect with read-only commands (`git status -sb`, `git log --oneline --graph -n 8`, `git reflog -n 8`). Do not run branch-mutating or destructive git commands.
2. Explain in plain words what happened on their branch.
3. Give 2 or 3 safe recovery options with pros and cons, recommended one first, and put the exact `git` commands in a code block for them to run.

## Routing

- Repo setup or migration: suggest `/just-setup`
- Throwaway logic or visual UI prototype: suggest `/just-prototype`
- Standalone research or docs/API investigation: load `just-research`
- Building, changing, or refactoring: load `just-develop`
- Bug or slowdown: load `just-debug`
- Code review, repo audit, or `shortcut:` debt check: load `just-review`
- Finishing a branch or opening a PR: load `just-ship`
- Switching client, session, or teammate: suggest `/just-handoff`
