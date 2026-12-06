# Code review rubric

Reference for `just-code-review`. It covers both modes: diff review and repository audit.

## 1. Reviewer roles

| Role | Input | Answers |
| --- | --- | --- |
| Reviewer A — Standards & Callers | Modified files, exact call sites, configs | Is this correct, safe, and consistent with the repo? |
| Reviewer B — Spec & Anti-Tautology | Diff, plan or user request, tests | Does this do only what was asked, and do the tests prove it? |

Both reviewers start cold. Pass an isolated task block with the base and head refs, the file list,
and the plan path. Never pass the conversation transcript. On Codex use `fork_turns: "none"`.

## 2. Severity and grouping

Group findings under three headings; never invent a fourth.

- **Must fix:** a defect, security issue, data risk, broken contract, or missing verification on a
  `Reversible: no` change.
- **Should fix:** a design or maintainability problem that will bite soon, or a test that proves
  less than it claims.
- **Nice to have:** naming, readability, or local simplification with no behavioral risk.

If a finding is speculative, verify it or omit it. A review that reports unverified concerns erodes
trust faster than a review that misses a minor issue.

## 3. Four-line finding template

```text
What: <file:line and the changed behavior>
Problem: <why it is wrong or risky, in plain English>
Fix: <the smallest concrete change>
If skipped: <user-visible consequence>
```

Keep each line short. No jargon without a plain-language gloss. Quote at most one short snippet.

## 4. Reviewer A checklist

- **Correctness:** boundary values, empty inputs, null/undefined, error paths, retries, idempotency.
- **Trust boundaries:** authentication, authorization, input validation, injection, path traversal,
  unsafe deserialization, secrets in logs.
- **Callers:** every changed signature is updated at all call sites; no silent behavior change for
  existing callers.
- **Real load:** query counts, N+1 patterns, large payloads, unbounded reads, missing timeouts.
- **Concurrency:** shared mutable state, races, locks held across I/O, ordering assumptions.
- **Fowler smells:** duplicated logic, long functions, feature envy, primitive obsession, data
  clumps, shotgun surgery, speculative generality.
- **Repo consistency:** naming, error style, logging, module boundaries, and existing patterns.

Cite `just-code-design` for design rules; do not restate the ladder or seam rules here.

## 5. Reviewer B checklist

- **Scope:** every hunk maps to the plan or the user request. Unrelated cleanup is flagged as scope
  creep, even when it is good cleanup.
- **Spec match:** renamed concepts, changed defaults, and altered errors are checked against the
  stated contract.
- **Tautological tests:** tests that assert the implementation back to itself, mock the unit under
  test, or would pass with the feature removed.
- **Coverage of risk:** each `Reversible: no` change has a test for the failure mode, not only the
  happy path.
- **Migration safety:** backward compatibility, rollback path, data backfill, and ordering.
- **Docs drift:** user-visible behavior changes update the matching docs or changelog.

## 6. `CLAIM -> DOUBT -> RECONCILE`

Use on every `Reversible: no` change and on any security-sensitive diff.

1. **CLAIM:** restate what the change promises in one sentence.
2. **DOUBT:** attack it with worst-case inputs, concurrent callers, partial failure, retries,
   rollback, and a hostile client.
3. **RECONCILE:** either show evidence the claim holds under those attacks, or record the residual
   risk as a `Must fix` finding.

A claim that survives only the happy path is not reconciled.

## 7. `shortcut:` debt ledger

The canonical comment shape is:

```text
shortcut: <limit>, <upgrade trigger>
```

Example: `shortcut: single-process cache, replace with Redis when a second writer appears`.

Ledger columns:

| Location | Limit | Upgrade trigger | Status |
| --- | --- | --- | --- |
| `path:line` | what the shortcut assumes | the event that invalidates it | `ok` / `no-trigger` / `expired` |

Rules:

- `no-trigger` is a finding: the note records debt but not when to repay it.
- `expired` is a finding: the stated trigger has already happened in the codebase.
- A high-churn module with a raw third-party import and no `shortcut:` note is a review candidate,
  not automatically a defect.

## 8. Verification and verdict

Before writing the verdict:

- Open every cited file at the cited line.
- Re-run the relevant test or command when a finding depends on behavior.
- Remove findings that duplication or context explains away.

Verdict footers:

- Diff review: `Verdict: Ship | Fix <N> first` and `Not checked: <areas>`.
- Repo audit: `Verdict: Top <N> fixes | Nothing critical` and `Not checked: <areas>`.

`Not checked` is mandatory. Name the areas you did not inspect: generated code, vendor trees,
infrastructure, performance under production load, or hosts you could not run.
