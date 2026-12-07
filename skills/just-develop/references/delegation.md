# Delegation: thin coordinator

Delegate work whose output is a digest; keep work whose output is a decision. Thresholds follow reading volume, not task count. Delegation protects the main chat's focus; it is not free and total tokens can rise.

## Delegate when any is true
- Discovery needs reading more than 5 files, or an unfamiliar subsystem.
- External facts need primary-source research.
- Debug output exceeds about 50 lines, or more than one hypothesis is in play.
- A slice has its own file set and exact verify command, and the coordinator has not already read those files.
- A cold plan or diff review is due.

## Keep in the coordinator
- Edits of at most 3 files with nothing to explore, and single-file questions.
- Decisions, trade-offs, and approvals.
- Tools only the coordinator can reach (MCP servers, browser sessions, permission prompts).
- Serial builds and anything holding a shared resource (build dir, IDE, port, database).

## Dispatch and return
- State the model tier (Fast, Execution, Strong); an unset tier may inherit the most expensive one.
- The worker returns at most 20 lines, no preamble: changed files, `commit: <short-sha>`, exact verify command and exit code (failure tail if red), up to 5 facts with code pointers or URLs, up to 3 open questions with the default it would take.
- Spot-check one claim per worker against the real file before relying on it.

## Fallback ladder
1. Subagent with a fresh context.
2. A separate fresh session or thread, if the host offers one.
3. Inline: read only the files named, note the facts before deciding, and end with `Delegation: inline (<reason>)`.

Never claim a worker or isolation that did not exist.
