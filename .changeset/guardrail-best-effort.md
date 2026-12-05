---
"just-develop": minor
---

The guardrail now also denies hook-skipping and history-rewriting git forms: `-c core.hooksPath`, `config core.hooksPath`, alias config, `rebase`, `update-ref`, `filter-branch`, `tag -d/-f`, `reset --keep/--merge`, `reflog expire/delete`, `SKIP=` env, and inline python/node or `Start-Process` calls to blocked git. Docs now call it a best-effort filter, not a security boundary.
