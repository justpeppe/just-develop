---
name: just-ask
description: "Use when a goal lacks a concrete outcome, has open user decisions, or git is stuck."
---

# just-ask

Close open decisions before any build work, or explain a stuck git state.

## Gather facts first
Inside a repository, launch a Fast read-only subagent (or inspect directly if no subagent tool exists) to collect facts before asking. Skip lookup when no repository exists.

Start every subagent with a fresh context window; pass only an isolated task block and exact file paths.

## Ask in rounds
1. Map unresolved decisions as a dependency tree. Ask only the frontier: 1-3 questions per round.
2. Format each question:
   - `❓ Q1:` the decision
   - `➡️ Recommended:` an option phrased so "yes" accepts it
   - `Alternatives:` 1-2 short options with trade-offs
3. On risk, irreversible effects, or user confusion, switch to full plain prose in the user's language with one concrete example.

## Git first-aid (read-only)
When git is stuck, run `git status -sb`, `git log --oneline --graph -n 8`, and `git reflog -n 8`. Explain the state plainly and give safe copy-paste commands for the user to run. Never run history-rewriting or branch-mutating commands yourself.

## Done when
Frontier choices are closed. Then call the next Auto skill with `Call the Skill tool with "<name>"` (one skill per call), or tell the user to run `/just-setup`, `/just-rewind`, or `/just-handoff` when one of those fits.
