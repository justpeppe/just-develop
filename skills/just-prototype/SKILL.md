---
name: just-prototype
description: Use when building a throwaway prototype to test a logic or state model or compare visual UI directions before implementing.
disable-model-invocation: true
---

# just-prototype

Build a low-friction, strictly throwaway prototype to answer one design or logic question before writing production code.

## Rules

- Keep every prototype disposable: do not polish it for production or merge it.
- Keep state in-memory with zero database, auth, or backend setup.
- Put visual prototypes (and standalone HTML sandboxes) under `.just/playground/<slug>/`. Before writing there, verify `.just/` is excluded by `.gitignore` or `.git/info/exclude` (or suggest `/just-setup`).

## Pick the branch

1. **Logic or state model** ("does this state machine or flow feel right?"):
   - Create a single self-contained HTML file at `.just/playground/<slug>/index.html` with zero build steps.
   - Include free-play controls and tabbed walkthroughs that exercise key states and edge cases.
2. **Visual UI exploration** ("what should this interface look like?"):
   - Build 2 or 3 distinct layout/interaction directions under `.just/playground/<slug>/` with a floating or top switcher bar to compare them side by side.
   - Apply `just-ux-and-ui` basics (contrast, keyboard focus, all 4 UI states) only where needed to judge the real UX.

## Done when

- The prototype opens or runs with a single command or file open, answers the target question, and `.just/playground/<slug>/` is marked for removal before `/just-ship`.
