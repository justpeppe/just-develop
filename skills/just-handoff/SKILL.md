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
- Goal, completed items, open blockers, and the next concrete action.
- Suggested next skill and a copy-paste starter prompt.

## Step 3 — Write the note

Path: `<temp>/handoff-<YYYY-MM-DD>-<HHMM>-<slug>.md`. Minutes prevent same-day overwrites; the slug
is lowercase words joined by hyphens.

Use this structure:

```markdown
# Handoff — <goal>

- Timestamp: <YYYY-MM-DD HH:MM>
- Branch: <branch> | detached HEAD <short-sha>
- Status: <git status -sb summary>

Re-verify `git status -sb` and test outputs before acting.

## Goal
<one paragraph>

## Completed
- <item with repo-relative pointer>

## Open blockers
- <blocker and what is needed>

## Context pointers
- `<path>:<lines>` — <why it matters>

## Next step
<one concrete action>

Suggested next skill: `<skill-name>`

Starter prompt:
> <copy-paste prompt>
```

## Step 4 — Redact before writing

Apply these rules to every section, including quoted commands and outputs:

- Replace secrets with `<redacted>`: access keys, API tokens, private-key blocks, bearer tokens,
  passwords, cookies, and connection strings with credentials.
- Replace machine home prefixes with `<home-dir>`; never write an absolute home path or an absolute
  Windows user path.
- Keep pointers repo-relative, in `path:lines` form. Never paste whole files or long log dumps.
- Remove personal names, email addresses, and local-only configuration values.
- If a fact cannot be stated without a secret, describe where it lives instead of copying it.

## Step 5 — Print the exact path and STOP

- Print the absolute path of the written file so the user can open it.
- State that the OS temp folder is local to this machine: to hand off to a teammate on another
  machine, the user must copy or share that file.
- Do not summarize the whole note again, do not start the next task, and do not invoke another
  skill. Stop after printing the path.

## Done when

- The note exists at the printed path with the required sections.
- Zero secrets and zero machine home paths remain in it.
- The path is printed once and the session stops.
