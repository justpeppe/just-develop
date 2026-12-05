---
name: just-aim-higher
description: Survey codebase, target docs, and industry prior art before locking any design or options. Trigger on just-aim-higher, new algorithms/UX/storage, or technical uncertainty in /just-develop.
---

# just-aim-higher

If the user writes `skip`, go straight to the smallest working solution.

## Gather evidence first

Before proposing options, check three places:
1. Codebase: current files, symbols, callers, and any ADRs or glossaries.
2. Standards and packages: survey RFCs, primary docs, and live registries (`PyPI`, `npm`, `GitHub`, `HF`) for the industry standard, preferring mature libraries over custom code unless a verified blocker exists.
3. Project docs: requirements, latency targets, and constraints.

Write a short `Prior-Art Matrix` citing primary sources (official docs, RFCs/PEPs, or repo `file:symbol` precedents) for each non-trivial decision area, why it fits, and what standard naming/conventions apply.

## Propose options and wait

Present 3 options (2 if no third is viable), with the standard-backed `(Recommended)` option first, cited primary sources, pros, cons, and an executable outside judge for each. Stop and wait for the user to pick one before writing code or a spec.
