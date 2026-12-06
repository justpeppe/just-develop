# Goldfish review (plan gate)

Used by `just-develop` for Tracks 3 and 4 before the user approves a plan.

## Elephant rule
Draft `.just/<slug>/plan.md` completely, with zero implementation code, before spawning the Goldfish.

## Allowed Goldfish inputs (only these)
- `.just/<slug>/plan.md`
- repo `AGENTS.md` / `CLAUDE.md` if present
- files the plan cites

No chat history. On Codex, spawn with `fork_turns: "none"`.

Start every subagent with a fresh context window; pass only an isolated task block and exact file paths.

## Fallback (never fake it)
If the host lacks subagent tools or context isolation, run the review in a separate fresh pass or session if available. Otherwise state `Not checked: fresh subagent isolation unavailable`.

## Passes
1. **Comprehension:** can the Goldfish restate goal, tasks, and verify commands from the plan alone?
2. **Adversarial Critic:** missing dependencies, unverifiable tasks, hidden one-way steps, wrong `Review:` or `Reversible:` flags.
3. **YAGNI:** tasks or abstractions the goal does not need.

## Cap
At most 2 blocker-fix rounds, tracked as `Round 1/2` and `Round 2/2`. If round 2 still fails, escalate to the user.

End with `Verdict: Approve | Revise <N> first` and `Not checked: <areas>`.
