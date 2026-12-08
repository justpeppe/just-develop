# Code review checklist

Reference for `just-code-review`. Covers both modes: diff review and repository audit.

## 1. Two cold review passes

| Pass | Input | Answers |
| --- | --- | --- |
| Pass 1 — Code, Callers & Safety | Modified files, exact call sites, configs | Is this correct, safe, and consistent with the repo? |
| Pass 2 — Scope, Contract & Test Proof | Diff, plan or user request, tests | Does this match the contract, and do the tests prove it? |

Both reviewers start cold. Pass an isolated task block with the diff scope (refs or working tree),
the file list, and the plan path. Never pass conversation history. On Codex set `fork_turns: "none"`.

## 2. Severity levels

Group findings under three headings only:

- **Must fix:** a defect, security vulnerability, data risk, broken contract, or unproved
  `Reversible: no` change.
- **Should fix:** a maintainability or coupling risk likely to bite soon, or a test that proves less
  than it claims.
- **Nice to have:** naming, readability, or local cleanup with zero behavioral risk.

Verify every concern against real files or omit it. Unverified noise destroys review trust.

## 3. Finding card (3 fields)

```text
Location: <file, symbol or line> — <changed behavior>
Risk: <concrete failure or maintainability consequence if left unfixed>
Change: <smallest concrete fix>
```

Keep each field concise and plain-language. Quote at most one short snippet when needed.

## 4. Pass 1 checklist — Code, Callers & Safety

- **Correctness:** boundaries, empty inputs, null/undefined, error paths, retries, idempotency.
- **Trust boundaries:** auth, input validation, injection, path traversal, deserialization, logs.
- **Callers:** every signature change is updated across all call sites with no silent behavior drift.
- **Real load:** query counts, N+1 calls, large payloads, unbounded reads, missing timeouts.
- **Concurrency:** shared mutable state, races, locks across I/O, ordering assumptions.
- **Structural smells:** duplicated logic, oversized functions, tangled modules, dead code.
- **Symptom patches:** silent null returns, sleeps, one-shot skip flags, swallowed exceptions,
  pass-through wrappers, special cases in core logic, boolean-flag soup.
- **Lifecycle:** startup order, shutdown, cancellation, and release of handles and subscriptions.
- **Repo consistency:** naming, error style, logging, boundaries, and local conventions.

Calibration (readable even without `just-code-design`):
- **Report when:** illegal state combinations are representable (`Must fix` / `Should fix`), unparsed external data is trusted deep in core logic (`Must fix` / `Should fix`), or domain logic tangles I/O and blocks clean testing (`Should fix`).
- **Drop when:** a small single-caller helper genuinely isolates an I/O boundary or invariant, naming already follows local conventions, or a micro-optimization has no proven load impact. Never drop correctness, security, data-loss, or Safety Floor findings.

Cite `just-code-design` rather than repeating its design principles here.

## 5. Pass 2 checklist — Scope, Contract & Test Proof

- **Scope:** every hunk traces to the plan or user request; flag unrelated edits as scope creep.
- **Contract match:** renamed symbols, changed defaults, and altered errors match the agreed spec.
- **Tautological tests:** reject tests that compute expected output from implementation logic, mock
  the unit under test, or stay green with the behavior broken.
- **Risk coverage:** every `Reversible: no` change tests failure and rollback paths, not just happy
  paths.
- **Weakened proof:** removed or loosened assertions, skipped tests, raised thresholds or timeouts.
- **Origin:** mark each failure or finding as introduced by this diff or pre-existing.
- **Docs drift:** user-facing behavior changes update the matching docs or changelog.

## 6. Worst-Case Check

Required on every `Reversible: no` change and any security-sensitive diff:

1. **Promise:** restate what the change guarantees in one sentence.
2. **Failure & abuse cases:** test the guarantee against worst-case inputs, concurrent callers,
   partial failures, retries, rollback, and hostile clients.
3. **Proof or blocker:** show concrete code/test evidence that the guarantee holds across all of
   those cases, or file a `Must fix` finding.

## 7. `TODO / FIXME / HACK` debt ledger

Intentional simplicity compromises in `just-code-design` use standard comments with a clear revisit
condition (for example: `TODO: single-process cache; replace with Redis when a second writer appears`).

Ledger columns:

| Location | Note | Revisit condition | Status |
| --- | --- | --- | --- |
| file and line | current tradeoff or limit | event that requires revisiting | `ok` / `no-trigger` / `triggered` |

Rules:

- `no-trigger` is a finding: the comment records debt with no clear trigger to fix it.
- `triggered` is a finding: the trigger event already exists in the codebase.
- High-churn modules calling raw third-party packages with no revisit note are review candidates.

## 8. Verification and verdict

Before writing the verdict:

- Open every cited file and confirm each cited symbol, heading, or line exists.
- Re-run any test or command a finding relies on.
- For any finding resting on a number, date/timezone, regex, or encoding result, verify it with a short read-only script without importing the reviewed code; if blocked, list `not computed — <reason>` under `Not checked:`.
- Drop any claim contradicted by context or callers.

Verdict footers:

- Diff review: `Verdict: Ship` (when zero `Must fix` remain) or `Verdict: Fix <N> first` (`<N>` =
  `Must fix` count), plus `Not checked: <areas>`.
- Repo audit: `Verdict: Top <N> fixes | Nothing critical` plus `Not checked: <areas>`.

`Not checked` is mandatory: list areas not inspected (generated code, vendor trees, infrastructure,
load under production traffic, or hosts unavailable in this environment).
