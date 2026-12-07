---
name: just-aim-higher
description: "Use when the user weighs choices (X or Y, is it worth it) in architecture, algorithm, storage, library, tool or approach."
---

# just-aim-higher

Compare options by reading and analysis, then stop for the user's decision. Comparing by building throwaway code belongs to `just-develop` Track 1.

## Steps
1. Survey codebase patterns plus mature packages and standards. If external facts are missing, `Call the Skill tool with "just-research"` first.
2. Build a concise **Prior-Art Matrix**: existing repo patterns, official standards, mature packages.
3. Present 2-3 concrete options, `(Recommended)` first, each with pros, cons, and outside criteria (maintenance, license, size, fit).
4. **STOP and wait for explicit user approval.** Never auto-skip; proceed without approval only if the user writes `skip`.

## Record the decision
When the user approves a decision worth keeping, write it locally at `.just/decisions/<NNNN>-<slug>.md` with date, status, pros/cons, and source. Before the first write, ensure `.just/` appears once in the file printed by `git rev-parse --git-path info/exclude`. Never commit `.just/` and never edit `.gitignore`.

## Done when
The user confirms an option (or writes `skip`). If building follows, `Call the Skill tool with "just-develop"`.
