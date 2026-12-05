---
name: just-handoff
description: Fire-and-forget handover across sessions, clients, or teammates: writes a portable note in $TMPDIR with secret redaction, staleness warning, and Suggested next skill.
disable-model-invocation: true
---

# just-handoff

Use this only when handing off ownership with nothing expected back: switching clients (`Claude Code`, `Codex`, `Antigravity`), switching directories/worktrees, passing to a teammate, or forking a side task. If you are staying in the same client and workspace, continue directly, `/compact`, or use a subagent instead.

Write one markdown file in `$TMPDIR` (or `%TEMP%` on Windows), never inside the repo:
- Timestamp, repo name, branch, `HEAD` commit hash, and a note to re-verify `git status` and tests before acting.
- Paths to `.just/<slug>/plan.md`, open tasks, or changed files (never paste large files or raw chat logs).
- Verified passing/failing commands, remaining work, and open questions.
- Strip all tokens, credentials, local env paths, and private emails.
- End with `Suggested next skill` and one copy-paste starter prompt.

Give the user the file path and stop.
