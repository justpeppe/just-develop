---
name: just-ask
description: "Use when a request is vague or leaves user decisions open (make me an app, improve this), or git is stuck."
---

# just-ask

Close open decisions before any build work, or explain a stuck git state.

## Gather facts first
Start every subagent with a fresh context window; pass only an isolated task block and exact file paths.
Inside a repository, dispatch a Fast read-only subagent (or inspect directly if no subagent tool exists) to collect facts before asking. Skip lookup when no repository exists.

## Resolve Decision Blockers
1. Identify the 1-3 open decisions that actually change architecture, scope, or observable behavior. Defer minor details that have safe defaults.
2. Present each blocker cleanly without decorative icons:
   - `Decision 1 — <topic>`
   - `Default: <option phrased so "ok" accepts it>`
   - `Alternatives: <1-2 short options with trade-offs>`
3. Ask in tight rounds until no blocker remains. On risk, irreversible effects, or user confusion, switch to full plain prose in the user's language with one concrete example.

## Git first-aid (read-only)
When git is stuck, run `git status -sb`, `git log --oneline --graph -n 8`, and `git reflog -n 8`. Explain the state plainly and give safe copy-paste commands for the user to run. Never run history-rewriting or branch-mutating commands yourself.

## Done when
All decision blockers are closed. Then call the next Auto skill with `Call the Skill tool with "<name>"` (one skill per call), or tell the user to run `/just-setup`, `/just-rewind`, or `/just-handoff` when one of those fits.
