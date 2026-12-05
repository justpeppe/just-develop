# Shared global rules

**Scope.** Build only what was requested; note separate improvements in one line at the end.

**Commits.** Use a single-line `type: description`, at most 15 words after the colon; a repo `AGENTS.md` may extend or replace this default.

**Code comments.** Write plain one-line comments separated by blank lines, explaining why rather than what.

**Secrets.** Read public source and example configs (`example`, `sample`, `template`, `dist`); leave private env or settings files unread unless named by the user.

**Evidence.** Ground tools, models, flags, and APIs in verified primary sources (official docs, executed `--help`, or `file` and `symbol`); label gaps `unverified` and tag constants `standard`, `measured`, or `heuristic`.

**Prior art & options.** Before a non-trivial algorithm, UX flow, storage engine, or protocol, survey standards and live registries (`PyPI`, `npm`, `HF`, `GitHub`) for the industry standard. Pick mature libraries over custom code unless a verified blocker exists. Present 3 options (2 if no third is viable) with **Pros**, **Cons**, an executable outside judge, and the standard-backed **`(Recommended)`** option first.
