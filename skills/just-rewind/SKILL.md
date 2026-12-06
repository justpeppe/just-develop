---
name: just-rewind
disable-model-invocation: true
description: "Audit session friction, token waste, and agent docs/rules to route fixes to deterministic checks (/just-rewind)."
---

# just-rewind

Run ONLY when explicitly requested by the user; do not auto-invoke.

Audit the current session or a user-supplied transcript together with the repository's agent
environment, then route every fix to the lowest deterministic layer that can hold it.

## 1. Audit four dimensions

| Dimension | Look for |
| --- | --- |
| Navigation | Stale docs, missing pointers, dead links, wrong commands, agents searching for files that should be named |
| Tool economy | Files `> 20,000 B`, repeated reads of the same file, failed tool retries, oversized command output |
| Information access | Missing setup or run commands, undocumented environment variables, missing test or lint entry points |
| Rules and docs pruning | `No-op`, `Sediment`, `Environment Cache`, `Weak Context Pointer`, duplicate meanings across `AGENTS.md` and other docs |

Definitions of the four pruning labels are in the canonical glossary shipped with `just-develop`
(`just-develop/references/glossary.md`). Do not redefine them here.

## 2. Inspect logs safely

Never read an entire transcript or `.jsonl` file larger than 100 KB straight into context. Stream it
line by line through an inline Python 3 stdlib filter that truncates each printed snippet to
`<= 500 B` and redacts secrets and machine home paths **before** anything reaches stdout.

Unix and macOS launcher:

```sh
python3 -X utf8 -I -c '
import re, sys
PATTERNS = [
    ("secret", r"AKIA[0-9A-Z]{16}"),
    ("secret", r"gh[posu]_[A-Za-z0-9]{36}"),
    ("secret", r"github_pat_[A-Za-z0-9_]{20,}"),
    ("secret", r"sk-[A-Za-z0-9_-]{20,}"),
    ("secret", r"xox[abp]-[A-Za-z0-9-]{10,}"),
    ("secret", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("home", r"(?i)(?:[A-Za-z]:)?[\\/](?:Users|home)[\\/][^\\/\s]+"),
]
for number, line in enumerate(open(sys.argv[1], encoding="utf-8", errors="replace"), 1):
    for label, pattern in PATTERNS:
        line = re.sub(pattern, "<redacted-" + label + ">", line)
    snippet = line.encode("utf-8")[:500].decode("utf-8", "ignore")
    print(f"{number}: {snippet.rstrip()}")
' path/to/session.jsonl
```

Windows launcher: use `py -3 -X utf8 -I -c` with the same single-quoted body in Git Bash or
PowerShell. In `cmd.exe`, save the filter body to a temporary `.py` file outside the repository and
run `py -3 -X utf8 -I <file>`.

`rg` and `wc` may be used as optional Unix pre-checks, but they are never required. Report the
redacted evidence slice, never the raw record.

## 3. Write output only in a safe place

- Prefer printing the audit concisely in chat.
- To save a note, first ensure `.just/` appears once in the file returned by
  `git rev-parse --git-path info/exclude`, then write
  `.just/rewind/<YYYY-MM-DD>-<slug>.md`. Never edit `.gitignore`, and never commit `.just/`.
- Check the exclusion with Python or `grep -c` against that exact file, not with `git status -s`.

## 4. Route each fix to the earliest layer

1. Compiler, strict linter (`ruff`, `eslint`, `tsc`), formatter, or CI check.
2. Automated repository test, or an opt-in guardrail if the user already opted in.
3. On-demand skill (`SKILL.md` or `references/*.md`) or reviewer checklist.
4. Always-loaded rule (`AGENTS.md`) strictly as a last resort.

Prefer a deterministic check over prose in every case. When the fix is repository hygiene or
automation configuration, tell the user to run `/just-setup`; do not apply it here.

## Done when

- A Sources table is printed: `Finding | Evidence (file:line or redacted log slice) | Verified`.
- Every fix is routed to a numbered layer with the exact file to change.
- The footer reads `Verdict: <N> environment improvements routed | No action needed` and
  `Not checked: <areas>`.
