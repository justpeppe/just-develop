# Delegation: thin coordinator

Delegate work whose output is a digest; keep work whose output is a decision. Delegate by task shape, not by counting files or lines. Delegation protects the main chat's focus; it is not free and total tokens can rise.

## Delegate when any is true
- Read-only exploration: searching an unfamiliar area, tracing callers or data flow, or finding where something lives.
- External facts need primary-source research.
- Debugging: running a failing test suite or a noisy build, or triaging more than one hypothesis.
- A slice has its own file set and exact verify command, and the coordinator has not already read those files.
- A cold plan or diff review is due.

## Keep in the coordinator
- Reading a file the user or the plan already names, and questions about that file.
- Zero-behavior edits (typos, wording, comments, formatting) to named files.
- One trivial command with short output (a version check, `git status`).
- Decisions, trade-offs, and approvals.
- Tools only the coordinator can reach (MCP servers, browser sessions, permission prompts).
- Serial builds and anything holding a shared resource (build dir, IDE, port, database).

## Dispatch and return
- State the model tier (Fast, Execution, Strong); an unset tier may inherit the most expensive one.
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
