---
name: just-ask
description: "Use when a request is vague or leaves user decisions open (make me an app, improve this), or git is stuck."
---

# just-ask

Close open decisions before any build work, or explain a stuck git state.

## Gather facts first
Start every subagent with a fresh context window; pass only an isolated task block and exact file paths.
When the folder has project files (git or not), collect facts before asking. Read a file directly only when the user names it or you already know it is the target; otherwise give the search to a Fast read-only subagent that returns the named-field digest in `just-develop` `references/delegation.md`. Skip the lookup only when there are no project files.

Change no file in this skill. When any part of the request is destructive, irreversible, or unspecified, ask about it before any part is done; an empty or missing answer is not a yes, so stop and wait.

## Resolve Decision Blockers
1. Identify the 1-3 open decisions that actually change scope, cost, risk, or observable behavior. Defer minor details that have safe defaults.
2. Ask them all in one message, like a colleague would: for each, what it changes in everyday terms, a safe default phrased so "ok" accepts it, and 1-2 short alternatives with their trade-off. No decorative icons or internal jargon.
3. Never let "ok" default into deleting data or files, spending money, publishing or sending, an irreversible step, or discarding changes: ask for an explicit yes naming it.
4. After asking, end your turn and wait for the reply. Never adopt your own defaults as answers or build anything first; an empty or missing reply (non-interactive run, failed question tool) means stop.
5. Ask another round only if a real blocker remains. On confusion, use full plain prose with one concrete example.

## Git first-aid (read-only)
First run `git rev-parse --is-inside-work-tree`; if this is not a git folder, say so plainly and stop the git checks. When git is stuck, run `git status -sb`, `git log --oneline --graph -n 8`, and `git reflog -n 8`. Explain the state in plain words and give safe copy-paste commands for the user to run. Never run history-rewriting or branch-mutating commands yourself.

## Done when
The user's reply closed every decision blocker. If `just-develop` called this skill, return to it instead of calling it again. Otherwise call the next Auto skill with `Call the Skill tool with "<name>"` (one skill per call), or tell the user to run `/just-setup`, `/just-rewind`, or `/just-handoff` when one of those fits.
