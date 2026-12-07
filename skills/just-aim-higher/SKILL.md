---
name: just-aim-higher
description: "Use when the user weighs choices (X or Y, is it worth it) in architecture, algorithm, storage, library, tool or approach."
---

# just-aim-higher

Compare options by reading and analysis, then stop for the user's decision. Comparing by building throwaway code belongs to `just-develop` Track 1.

## Steps
1. Survey codebase patterns plus mature packages and standards. If external facts are missing, `Call the Skill tool with "just-research"` first; date every external fact (`Verified: YYYY-MM-DD`).
2. Build a concise **Prior-Art Matrix**: existing repo patterns, official standards, mature packages.
3. Present 2-3 concrete options, `(Recommended)` first. Describe each trade-off by its practical everyday effect, then outside criteria (maintenance, license, size, fit). Never invent a third option.
4. Each option names an executable check from outside it (a test, benchmark, or conformance suite that could prove it wrong). A custom build must also name the concrete blocker that rules out the existing choices.
5. **STOP and wait for explicit user approval.** Say that "ok" picks the recommended option, unless it deletes data, spends money, publishes, or cannot be undone: those need an explicit yes. Never auto-skip; proceed without approval only if the user writes `skip`.

## Record the decision
When the user approves a decision worth keeping, write it locally at `.just/decisions/<NNNN>-<slug>.md` with date, status, pros/cons, and source. In a git repo, before the first write, ensure `.just/` appears once in the file printed by `git rev-parse --git-path info/exclude`. Never commit `.just/` and never edit `.gitignore`.

## Done when
The user confirms an option (or writes `skip`). If `just-develop` called this skill, return to it instead of calling it again. Otherwise, if building follows, `Call the Skill tool with "just-develop"`.
