---
name: just-handoff
disable-model-invocation: true
description: "Write a one-way session handoff note in the OS temp folder with secret redaction (/just-handoff)."
---

# just-handoff

Run ONLY when explicitly requested by the user; do not auto-invoke.

Write one portable note that lets another session or teammate resume the work. This is a one-way
transfer: do not ask the receiving session anything and do not keep working after writing it.

## Step 1 — Resolve the OS temp directory

```sh
python3 -X utf8 -I -c "import tempfile; print(tempfile.gettempdir())"
```

On Windows use `py -3 -X utf8 -I -c "import tempfile; print(tempfile.gettempdir())"`.

Fallbacks when the launcher is unavailable: `$TMPDIR` then `/tmp` on Unix and macOS, `%TEMP%` then
`%TMP%` on Windows. Use the first path that exists and is writable.

## Step 2 — Gather the facts

- Current timestamp in `YYYY-MM-DD HH:MM`.
- Active branch, or the detached `HEAD` SHA when `git symbolic-ref --quiet HEAD` fails.
- `git status -sb` summary: modified, staged, untracked, ahead/behind.
- Outside git (`git rev-parse --is-inside-work-tree` says it is not a repository): write
  `Branch: none (non-git folder)`, and list changed and new files as the status.
- Goal, completed items, open blockers, and the next concrete action.
- Suggested next skill and a copy-paste starter prompt.

## Step 3 — Draft the note in memory

Draft the complete note in memory first; do not write anything to disk until Step 4 redaction is
applied. Target path for Step 4: `<temp>/handoff-<YYYY-MM-DD>-<HHMM>-<slug>.md` (minutes prevent
same-day overwrites; slug is lowercase words joined by hyphens).

Use this structure:

```markdown
# Handoff — <goal>

- Timestamp: <YYYY-MM-DD HH:MM>
- Branch: <branch> | detached HEAD <short-sha> | none (non-git folder)
- Status: <git status -sb summary, or changed files outside git>

Re-verify the file state (`git status -sb` in git) and test outputs before acting.

## Goal
<one paragraph>

## Completed
- <item with repo-relative pointer>

## Open blockers
- <blocker and what is needed>

## Context pointers
- `<path>` — <symbol, heading, or lines>: <why it matters>

## Next step
<one concrete action>

Suggested next skill: `<skill-name>`

Starter prompt:
> <copy-paste prompt>
```

## Step 4 — Redact, write, and verify

Before writing to `<temp>/handoff-<YYYY-MM-DD>-<HHMM>-<slug>.md`, redact every section in memory
(including quoted commands and outputs):

- Replace secrets with `<redacted>`: access keys, API tokens, private-key blocks, bearer tokens,
  passwords, cookies, and connection strings with credentials.
- Replace machine home prefixes with `<home-dir>`; never leave an absolute `/Users/...`,
  `/home/...`, or Windows `C:\Users\...` path in the text.
- Keep pointers repo-relative: file plus symbol or heading, with lines where that is not enough.
  Verify each exists. Never paste whole files or long log dumps.
- Remove personal names, email addresses, and local-only configuration values.
- If a fact cannot be stated without a secret, describe where it lives instead of copying it.

Write the redacted file, then verify it with this Python check before announcing the path (on
Windows use `py -3 -X utf8 -I -c`; in `cmd.exe`, save the Python body to a temporary `.py` file):

```sh
python3 -X utf8 -I -c '
import re, sys
CHECKS = [
    ("aws-key", r"\bAKIA[0-9A-Z]{12,}"),
    ("private-key", r"BEGIN [A-Z ]*PRIVATE KEY"),
    ("github-token", r"\b(?:gh[posu]_|github_pat_)[A-Za-z0-9_]{20,}"),
    ("api-key-sk", r"\bsk-[A-Za-z0-9_-]{20,}"),
    ("slack-token", r"\bxox[abp]-[A-Za-z0-9-]{10,}"),
    ("home-path", r"(?i)(?:[A-Za-z]:[\\/]{1,2}|(?<![A-Za-z0-9_./])[\\/]{1,2})(?:Users|home)[\\/]{1,2}[^\\/\s\"\x27]+"),
]
bad = []
with open(sys.argv[1], encoding="utf-8", errors="replace") as fh:
    for number, line in enumerate(fh, 1):
        for label, pattern in CHECKS:
            if re.search(pattern, line):
                bad.append((number, label))
if bad:
    for number, label in bad:
        print(f"line {number}: matched {label}")
    sys.exit(1)
print("clean")
' path/to/handoff.md
```

If any line matches, scrub the file and re-run until it prints `clean` with exit `0`.

## Step 5 — Print the exact path and STOP

- Print the absolute path of the written file so the user can open it.
- State that the OS temp folder is local to this machine: to hand off to a teammate on another
  machine, the user must copy or share that file.
- Do not summarize the whole note again, do not start the next task, and do not invoke another
  skill. Stop after printing the path.

## Done when

- The redacted note exists at the printed path with all required sections.
- The post-write redaction check printed `clean` with exit `0`.
- The path is printed once and the session stops.
