# Workflow

Read `~/.agents/profile/user.md` if it exists; keep always-on rule files under 200 lines total.

## Tracks

For any change request, any yes below means Guided Plan (`just-develop`); all no means Direct track:

1. Does the approach lack an in-repo precedent or verified source, or add or change an architecture, algorithm, UX flow, storage engine, or protocol?
2. Does it need >= 3 vertical slices?
3. Is any effect irreversible (survives `git revert`: data, migrations, external systems)?

- **Direct track:** propose a 5-line plan, get approval, build it, and run full checks.
- **Guided Plan:** invoke `just-develop` (phases, workers, and verification).

## Execution and safety

- Stay on the active `<type>/<slug>` branch; leave branch creation, switching, `main`, merges, and pushes to the user (except isolated parallel worktrees).
- **Backpressure:** compiler, real tests, and data invariants are the outside judge; "green" means the whole suite, not just the changed file. Keep checks strict (pause if a check itself is wrong), max 3 retries.
- **Circuit breaker:** pause and ask the user when code disproves a spec assumption, retries hit 3, an irreversible choice arises, or a UI screen needs visual sign-off.
