---
name: just-rewind
disable-model-invocation: true
description: "Audit session friction, token waste, and agent docs/rules to route fixes to deterministic checks (/just-rewind)."
---

# just-rewind

Run ONLY when explicitly requested by the user; do not auto-invoke.

When a `.jsonl` transcript file is provided, start telemetry-first by running the streaming filter
below so counts and redacted excerpts are deterministic. When auditing an in-chat session with no
transcript file, inspect the visible session evidence and the repository's agent docs directly.

## Step 1 — Audit three axes

| Axis | Look for |
| --- | --- |
| Context Waste | Files `> 20,000 B`, repeated reads of the same file, oversized command output |
| Workflow Friction | Repeated tool errors, stale docs, dead links, wrong or missing run/test/lint commands |
| Doc Pruning | `Redundant`, `Stale`, `Duplicated`, `Vague` rules or docs across `AGENTS.md` and other files |

Definitions of `Redundant`, `Stale`, `Duplicated`, and `Vague` live in
`just-develop/references/glossary.md`; do not redefine them here.

Re-verify factual claims in those docs (paths, commands, versions) against the repository now; a
contradicted claim is `Stale`.

## Step 2 — Run telemetry-first log filter safely

The streaming line filter works across JSONL transcripts (Claude Code, Codex, Antigravity,
OpenCode), pretty-printed JSON (Gemini CLI), and plain text logs. Never load an entire
transcript or log file larger than 100 KB straight into context. Stream it through an inline
Python 3 stdlib filter that redacts secrets and machine home paths BEFORE printing, caps each
printed line at `<= 500 B` UTF-8, limits printed records (default `200`), and aggregates errors,
largest record size, and repeated file reads.

Unix and macOS launcher (`path/to/session.jsonl [limit]`):

```sh
python3 -X utf8 -I -c '
import re, sys
PATTERNS = [
    ("secret", r"\bAKIA[0-9A-Z]{12,}"),
    ("secret", r"\b(?:gh[posu]_|github_pat_)[A-Za-z0-9_]{20,}"),
    ("secret", r"\bsk-[A-Za-z0-9_-]{20,}"),
    ("secret", r"\bxox[abp]-[A-Za-z0-9-]{10,}"),
    ("secret", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("home", r"(?i)(?:[A-Za-z]:[\\/]{1,2}|(?<![A-Za-z0-9_./])[\\/]{1,2})(?:Users|home)[\\/]{1,2}[^\\/\s\"\x27]+"),
]
ERR_RE = re.compile(r"(?i)\"is_error\"\s*:\s*true|\"status\"\s*:\s*\"(?:error|failed)\"|\"exit_?code\"\s*:\s*[1-9]\d*|\"error\"\s*:\s*(?:\"(?!\")|\{(?!\})|true)|\b(?:Error|Traceback|Exception):")
PATH_RE = re.compile(r"(?i)\"(?:file_?path|path|target_file|filename)\"\s*:\s*\"(?:\\\")?([^\"]+?)(?:\\)?\"")
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 200
total = errors = largest = 0
reads = {}
with open(sys.argv[1], encoding="utf-8", errors="replace") as fh:
    for number, line in enumerate(fh, 1):
        raw = line.rstrip("\r\n")
        total += 1
        largest = max(largest, len(raw.encode("utf-8")))
        for label, pattern in PATTERNS:
            raw = re.sub(pattern, "<redacted-" + label + ">", raw)
        if ERR_RE.search(raw):
            errors += 1
        for path in PATH_RE.findall(raw):
            if len(path) >= 2 and path.strip("\\"):
                reads[path] = reads.get(path, 0) + 1
        if number <= limit:
            prefix = f"{number}: "
            body = raw.encode("utf-8")
            cap = 500 - len(prefix.encode("utf-8"))
            if len(body) > cap and cap >= 3:
                snippet = body[: cap - 3].decode("utf-8", "ignore") + "..."
            else:
                snippet = body[:cap].decode("utf-8", "ignore")
            print(prefix + snippet)
if total > limit:
    print(f"... {total - limit} more records suppressed")
top = sorted(((c, p) for p, c in reads.items() if c >= 2), key=lambda x: (-x[0], x[1]))[:10]
rep = ", ".join(f"{p} x{c}" for c, p in top) or "none"
print(f"SUMMARY lines={total} errors={errors} largest={largest}B repeated={rep}")
' path/to/session.jsonl
```

Windows launcher: run `py -3 -X utf8 -I -c` with the same single-quoted body in Git Bash or
PowerShell. In `cmd.exe`, save the Python body to a temporary `.py` file outside the repository and
run `py -3 -X utf8 -I <file> path\to\session.jsonl`. Report only the redacted evidence slice and
the `SUMMARY` counters, never raw log lines.

## Step 3 — Write output only in a safe place

- Prefer printing the audit concisely in chat, opening with the top takeaways in plain words.
- Outside a git repository, do not use `.just/rewind/`: print in chat or use the OS temp directory.
- To save a note, use either:
  - the OS temp directory printed by `python3 -X utf8 -I -c "import tempfile; print(tempfile.gettempdir())"` (`py -3 ...` on Windows), which needs no git exclusion, or
  - `.just/rewind/<YYYY-MM-DD>-<slug>.md`, after ensuring `.just/` appears once in the file returned by `git rev-parse --git-path info/exclude`. Never edit `.gitignore`, never commit `.just/`, and verify with Python or `grep -c` against that exact file rather than `git status -s`.

## Step 4 — Route each fix to the earliest layer

**Rule Intake Gate:** before proposing any new rule or doc line, answer all four; one "no" drops it.

1. Is there observed evidence of a repeated or costly failure?
2. Is it still true when checked against the repository today?
3. Is it missing: not already enforced, written elsewhere, or default model behavior?
4. Does it belong to this repository rather than to one person or one session?

Then route what survives:

1. Compiler, strict linter (`ruff`, `eslint`, `tsc`), formatter, or CI check.
2. Automated repository test, or an opt-in guardrail if the user already opted in.
3. On-demand skill (`SKILL.md` or `references/*.md`) or reviewer checklist.
4. Always-loaded rule (`AGENTS.md`) strictly as a last resort.

Prefer a deterministic check over prose in every case. When the fix is repository hygiene or
automation configuration, tell the user to run `/just-setup`; do not apply it here.

## Done when

- A Sources table is printed: `Finding | Evidence (code pointer or redacted log slice) | Verified`.
- Every fix is routed to a numbered layer with the exact file to change.
- The footer reads `Verdict: <N> environment improvements routed | No action needed` and
  `Not checked: <areas>`.
