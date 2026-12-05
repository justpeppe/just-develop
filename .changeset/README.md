# Changesets

The flow version goes up only when behavior changes (a new entry in `DECISIONS.md`). A text fix does not bump.

1. Record a change: `npm run changeset`, choose the bump, write one line.
2. Bump and write the changelog: `npm run version`.
3. Tag the release (annotated): `npm run release-tag`.
4. Check version and tag agree: `npm run check-version`.

Needs Node 22.11 or later, only on the machine that runs these commands.
