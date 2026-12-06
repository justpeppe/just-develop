# Root cause and loops

Reference for `just-debug`. Read it when the reproduction is unclear, the failure is flaky, or a fix
has already missed twice.

## 1. The red-capable loop

A loop is red-capable when it meets all four checks:

1. **Deterministic trigger:** one command, one input, one environment.
2. **Actual failure:** it reproduces the user's symptom, not a different error.
3. **Fast:** it finishes in seconds, so you can run it dozens of times.
4. **Bidirectional:** removing the suspected cause makes it pass, not merely change the message.

Build the loop from the outside in: start with the command the user reports, then remove layers
(UI, HTTP, worker, database) until removing one more layer hides the bug. Stop there.

When no loop is possible, say so and list exactly what is missing: artifact, credentials, data
sample, timing window, or environment. An unverifiable fix is reported as a hypothesis, never as a
fix.

## 2. Flakes and the `100x` run

Run the repro in a counted loop and report the rate, not an anecdote:

```sh
for i in $(seq 1 100); do ./repro.sh >/dev/null 2>&1 || echo "fail $i"; done
```

On Windows Git Bash the same loop works; in PowerShell use
`1..100 | ForEach-Object { ./repro.ps1; if ($LASTEXITCODE -ne 0) { "fail $_" } }`.

Classify the flake before fixing it:

| Pattern | Likely cause | First probe |
| --- | --- | --- |
| Fails under parallel load | shared state, port, temp file | serialize the suite, log the shared key |
| Fails at a time boundary | clock, timezone, midnight rollover | freeze or inject the clock |
| Fails on retry only | cache, stale connection, leaked handle | log connection and cache identity |
| Fails on fresh CI only | ordering, missing seed, locale | run with a random seed in a fixed locale |
| Fails intermittently everywhere | race in async/threaded code | add ordered timestamps at each await/send |

A flake fixed by increasing a timeout is not fixed. Find what the timeout was hiding.

## 3. Minimization

- Delete half the input data and re-run; keep the half that still fails.
- Delete optional configuration, plugins, and middleware one at a time.
- Replace external services with recorded inputs only after the failure is stable.
- Stop when every remaining line is necessary for the failure.

A good minimized repro fits in one sentence: "When X, given Y, the system does Z instead of W."

## 4. Hypotheses and instrumentation

Write the hypothesis set before editing code:

```text
H1: <cause> because <observation>; falsified if <test>.
H2: ...
H3: ...
```

Rules for probes:

- Prefix every probe with `[DEBUG-xxxx]`, where `xxxx` is a short stable id.
- Print values, branch names, and timings; never print secrets or whole records.
- Put probes at seams (function entry/exit, network boundary, reducer), not inside expressions.
- Keep a list of every probe so Step 4 can remove all of them.
- Delete probes before the final verification run; a probe left behind is a defect.

## 5. The 3-Fix Breaker

Track attempts explicitly:

| Attempt | Change | Result | Ruled out |
| --- | --- | --- | --- |
| 1 | | | |
| 2 | | | |
| 3 | | | |

After the third failed attempt:

1. Stop changing code.
2. Restate the observed behavior and the assumed behavior side by side.
3. Ask whether the design makes the bug possible at all.
4. Bring the user a decision: change the design, change the requirement, or add the missing
   observability first.

Repeating the same hypothesis with cosmetic variations is the failure mode this breaker exists to
stop.

## 6. Common traps

- **Fixing the symptom:** silencing a warning, catching a broad exception, or retrying until green.
- **Testing the mock:** a regression test that passes when the real dependency is broken.
- **Scope creep:** refactoring the module while the bug is still unproven.
- **Guessing from the stack trace:** the throw site is often not the origin; walk the callers.
- **Ignoring the environment:** CI-only failures usually come from ordering, locale, or cleanup.

## 7. Exit checklist

- [ ] Red-capable loop recorded with its exact command.
- [ ] Flake rate measured with `100x` when intermittent.
- [ ] Repro minimized and stated in one sentence.
- [ ] Hypotheses written and each one confirmed or falsified.
- [ ] Regression test fails before the fix and passes after it.
- [ ] All `[DEBUG-xxxx]` probes removed.
- [ ] Branch suite and the original repro both pass.
