---
name: just-ux-and-ui
description: UI/UX usability and accessibility doctrine (WCAG 2.2 AA, latency limits). Trigger when creating, modifying, or reviewing any screen, form, window, page, or interactive flow.
---

# just-ux-and-ui

Apply these rules to any screen, form, or flow you create or edit. Note issues in untouched UI separately at the end.

If the repo has a design system (`DESIGN.md`, tokens, or shared components), use its palette, type, spacing, and primitives first.

- Show visible feedback within `0.1 s`; after `1 s` show a busy indicator; after `10 s` show progress and a cancel option.
- Label controls with domain terms from the repo docs or glossary.
- Cover all four states: loading, empty (with one clear next action), error (plain cause and recovery), and success.
- Support keyboard navigation (`Tab`, `Enter`, `Escape`, focus-visible), WCAG 2.2 AA contrast (`4.5:1` text, `3:1` UI), and `>= 44x44` touch targets.
- Check modified UI in a real browser or live runtime (rendered layout, all 4 states, interactive flows, and zero console/network errors), not static markup or compilation alone.
- Keep dialogs focused on one task, require confirmation for irreversible actions, and validate inputs inline with clear messages.
