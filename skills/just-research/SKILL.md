---
name: just-research
description: Investigate a question against primary sources in a fresh background subagent and save cited findings with Verified: YYYY-MM-DD dates.
---

# just-research

Delegate standalone research so the main conversation stays clean.

1. Launch one fresh-context background subagent (set `model:`) to investigate the question in parallel or asynchronously.
2. Ground every claim in **primary sources** (official docs, source code, RFCs/PEPs, first-party APIs), not secondary blog posts or memory.
3. Stamp findings with `Verified: YYYY-MM-DD`, cite exact URLs or `file:symbol` references, and mark unverified gaps explicitly as `unverified`.
4. Write one concise Markdown report covering:
   - **Question:** what was investigated.
   - **Key Findings:** concrete facts with primary citations.
   - **Open Gaps:** anything `unverified` or requiring live credentials/runtime.
5. **Where to save:** match the repository's existing research/notes directory if one exists (e.g., `docs/research/` or `docs/notes/`); otherwise save locally in `.just/research/<YYYY-MM-DD>-<slug>.md` (gitignored) and tell the user the path so they can promote it to tracked docs if desired.
