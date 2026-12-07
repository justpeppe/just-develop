---
name: just-research
description: "Use when news, releases, versions, an external API, library, standard or spec needs current primary sources, or the user asks if we must act."
---

# just-research

Collect verified facts about news, releases, versions, or an external API, library, standard, or spec. Design choices stay in `just-aim-higher`; never prescribe an implementation.

## Step 1 — Anchor date and check repo exemplars
Note today's date (`YYYY-MM-DD`) and anchor every search to it. For this repo's or its language's conventions, read repo exemplars first, then general knowledge.

## Step 2 — Research primary sources
Start every subagent with a fresh context window; pass only an isolated task block and exact file paths.
Launch one Fast background subagent restricted to primary sources: official docs, source code, RFCs/PEPs, live registries and APIs. Without subagents, research here one source at a time and end with `Delegation: inline (<reason>)`.

## Step 3 — Stamp sources and verdict
Stamp every claim `Verified: YYYY-MM-DD` with a URL or a code pointer (file plus symbol, heading, or line). Label anything unconfirmed `unverified`. If asked "must we change or act?", answer `Act now | Plan | Nothing` with the evidence from the source and from this repo.

## Output
- **Casual question:** answer in chat, plain and short, with sources. Write no file.
- **Feeds project work:** save a report with **Question**, **Key Findings**, **Open Gaps** in an existing repo research folder (`docs/research/`, `docs/notes/`), or locally at `.just/research/<YYYY-MM-DD>-<slug>.md`. In a git repo, before the first write there, ensure `.just/` appears once in the file printed by `git rev-parse --git-path info/exclude`. Never edit `.gitignore`. Confirm the saved file exists, then print its path.

## Boundaries
- Never call `just-aim-higher`; it may call this skill, not the reverse.
- If another skill called this one, return to it.
- Timeless conceptual or git questions do not need this skill.

## Done when
Every claim has a primary source or an `unverified` tag, and any saved file was confirmed on disk.
