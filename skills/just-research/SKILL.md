---
name: just-research
description: Research a topic, API, or codebase question against primary sources in a fresh background subagent and save a cited report (Verified: YYYY-MM-DD).
---

# just-research

Delegate standalone research so the main thread stays clean.

1. Launch one fresh-context background subagent (set `model:`) to read and gather evidence asynchronously.
2. Ground every claim directly in **primary sources** (official docs, source code, RFCs/PEPs, first-party APIs), citing exact URLs or `file:symbol` references.
3. Stamp findings `Verified: YYYY-MM-DD`, and label any unconfirmed claim or missing runtime fact `unverified`.
4. Write one Markdown report with **Question**, **Key Findings** (primary citations), and **Open Gaps**.
5. **Save path:** match the repository's existing research/notes directory (`docs/research/`, `docs/notes/`); when none exists, write locally to `.just/research/<YYYY-MM-DD>-<slug>.md` (gitignored) so the user can promote it if desired.

Done when every claim carries a primary source or `unverified` tag and the saved file path is reported.
