# Cold Plan Review (Goldfish gate)

Used by `just-develop` for Tracks 3 and 4 before asking the user to approve a plan.

## Plan Author rule
The **Plan Author** drafts the plan folder's `plan.md` (`.just/plans/<slug>/`) completely, with zero implementation code, before launching the **Cold Reviewer** (the "Goldfish" fresh-context check).

## Allowed Cold Reviewer inputs (only these)
Start every subagent with a fresh context window; pass only an isolated task block and exact file paths.
Send zero chat history (on Codex, spawn with `fork_turns: "none"`). Give the Cold Reviewer only:
- the plan folder's `plan.md`
- repo `AGENTS.md` / `CLAUDE.md` if present
- files the plan cites

## Fallback (never fake it)
If the host lacks subagent tools or context isolation, run the review in a separate fresh session if available. Otherwise state `Not checked: fresh subagent isolation unavailable`.

## Three checks
1. **Self-Contained:** can the Cold Reviewer restate goal, tasks, and verify commands from the plan alone?
2. **Gaps & Risk:** missing dependencies, unverifiable tasks, hidden one-way steps, wrong `Review:` or `Reversible:` flags.
3. **Cut Scope:** tasks or abstractions the stated goal does not need.

## Cap
At most 2 blocker-fix rounds, tracked as `Round 1/2` and `Round 2/2`. If Round 2 still fails, escalate to the user.

End with `Verdict: Approve | Revise <N> first` and `Not checked: <areas>`.
