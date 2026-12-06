---
name: just-research
description: "Use when an unfamiliar external API, standard, or spec needs primary-source lookup."
---

# just-research

Collect verified facts about an external API, standard, or spec. Facts only; no architecture recommendations.

## Steps
1. Launch one Fast background subagent restricted to primary sources: official docs, source code, RFCs/PEPs, live APIs.

   Start every subagent with a fresh context window; pass only an isolated task block and exact file paths.
2. Stamp every claim `Verified: YYYY-MM-DD` with a URL or `file:line`. Label anything unconfirmed `unverified`.
3. Write the report with three sections: **Question**, **Key Findings**, **Open Gaps**.
   - Save it in an existing repo research folder (`docs/research/`, `docs/notes/`), or
   - locally at `.just/research/<YYYY-MM-DD>-<slug>.md`. Before the first write, ensure `.just/` appears once in the file printed by `git rev-parse --git-path info/exclude`. Never edit `.gitignore`.

## Boundaries
- Never call `just-aim-higher`; it may call this skill, not the reverse.
- Pure conceptual or git questions do not need this skill.

## Done when
Every claim has a primary source or an `unverified` tag, and the saved file path is printed.
