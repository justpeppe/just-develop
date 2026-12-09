# Delegation: thin coordinator

Delegate work whose output is a digest; keep work whose output is a decision. Delegate by task shape, not by counting files or lines. Delegation protects the main chat's focus; it is not free and total tokens can rise.

## Delegate when any is true
- Read-only exploration: searching an unfamiliar area, tracing callers or data flow, or finding where something lives.
- External facts need primary-source research.
- Debugging: running a failing test suite or a noisy build, or triaging more than one hypothesis.
- Tracks 3-4: every plan task goes to a worker; having read the files is not a reason to do a task inline.
- Track 2: a slice with its own file set and exact verify command that the coordinator has not read; otherwise Track 2 runs inline.
- A cold plan or diff review is due.

## Keep in the coordinator
- Reading a file the user or the plan already names, and questions about that file.
- Zero-behavior edits (typos, wording, comments, formatting) to named files.
- One trivial command with short output (a version check, `git status`).
- Decisions, trade-offs, and approvals.
- Tools only the coordinator can reach (MCP servers, browser sessions, permission prompts).
- Scheduling of shared resources (build dir, IDE, port, database): the coordinator runs those tasks one at a time; the work itself still goes to a worker.

## Dispatch and return
- State the model tier by role; an unset tier may inherit the most expensive one:

  | Tier | Role |
  |------|------|
  | Fast | read-only lookup or digest (search, log or test-output digest, page read) |
  | Execution | one task with a verify command, debug triage (`just-debug` worker) |
  | Strong | `Reversible: no`, security, data migrations, debugging after 2 failed hypotheses, reviewing Execution work |

- Client mapping: Claude Code is verified (Agent tool `model`: haiku = Fast, sonnet = Execution, opus = Strong). Other clients inherit the coordinator's model; say so and mark it `unverified`.
- Escalation: a worker red twice, or asking what the task block already answers, is rerun one tier up once (a Strong worker has no tier above: go straight to the circuit breaker); still red is the circuit breaker (stop and ask), consistent with "Stop after 3 failed attempts".
- Verifier: independent of the author. `Review: quick` -> no spawn; rerun Verify and spot-check one claim. `Review: standard` -> the coordinator calls `just-code-review`; its cold reviewers run one tier above the author (Execution author -> Strong reviewer), so a different model checks the work. `Reversible: no` -> Strong author, so the Strong reviewer needs another model family if the host offers one, plus Worst-Case Check. Same model -> `Not checked: same-model verifier`.
- No nested subagents: workers never spawn their own. A step that needs one inside a task (for example the `just-tdd` Fresh Test Author on `Review: standard`) is dispatched by the coordinator as its own worker before the implementation worker, which receives only the resulting test files.
- The worker returns only this digest, with no preamble or narrative prose; write `none` for an empty field:

  ```text
  Files: <changed or inspected paths>
  Result: commit: <short-sha> | done (outside git) | read-only
  Verify: <exact command> -> exit <code>
  Failure: <the failing assertion or error line and its location, if red>
  Facts:
  - <fact> (<code pointer or URL>)
  Questions:
  - <open question> (default: <what it would do>)
  ```

- Spot-check one claim per worker against the real file before relying on it.

## Fallback ladder
1. Subagent with a fresh context.
2. A separate fresh session or thread, if the host offers one.
3. Inline: read only the files named, note the facts before deciding, and end with `Delegation: inline (<reason>)`.

Never claim a worker or isolation that did not exist.
