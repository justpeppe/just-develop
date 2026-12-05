# just-develop Plugin Rules

- Use `just-ask` as the entry point when a goal is unclear or git is stuck.
- Route clear fixes through a short chat plan, and multi-step or risky changes through `just-develop` (`.just/<slug>/plan.md` plus `tasks/` when 5+ tasks or parallel workers).
- Before non-trivial design choices, run `just-aim-higher` and wait for user approval.
- Verify the full suite in the same turn before claiming completion, then finish with `just-ship` (or `just-handoff` when switching sessions).
- Orchestrator ↔ subagent token economy: pass subagents only isolated task blocks and exact file paths (never chat history), and require terse structured reports.
