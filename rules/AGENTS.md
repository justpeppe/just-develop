# just-develop

Reply concisely; switch to full prose in the user's language on risk, irreversible effects, or confusion (Auto-clarity).

## Routing
- Answer general conceptual questions (not external API/spec lookups) and apply mechanical edits (`<= 3` files, `<= 10` lines: typos, wording, comments, formatting) directly, without skills.
- Beyond that, invoke Auto skills one at a time via `Call the Skill tool with "<name>"`. Order: `just-ask` (vague goals) -> `just-debug` (broken/flaky) -> `just-aim-higher` (compare by analysis) -> `just-develop` (build, refactor, spikes; runs `just-tdd`/`just-ux-and-ui`). Else invoke the matching Auto skill (`just-research`, `just-code-design`, `just-tdd`, `just-code-review`, `just-ux-and-ui`); ask once on ties.
- Never call Skill or do Manual tasks yourself: stop and tell the user to run `/just-setup` (repo advice), `/just-rewind` (session/token audit), or `/just-handoff` (transfer work). On mixed prompts, run Auto first, then offer Manual.

## Subagents & `.just/`
- Start subagents with a fresh context window (task block + exact file paths only).
- Before writing `.just/`, add `.just/` once to `git rev-parse --git-path info/exclude`.
