# Local A/B evals

A small, reproducible harness that measures whether this plugin's skills change what small models
actually do. Each case runs twice: **arm A** without the plugin and **arm B** with the relevant
skill text. A case "passes" only on observable behavior (commands that really ran, exact values,
literal footers, generated code), never on how confident the reply sounds.

> **Contributor tooling only.** It never runs in CI and never on plugin users' machines. It calls
> model CLIs that consume paid or rate-limited quota. CI only runs the deterministic grader tests in
> `tests/test_eval_graders.py`.

## Run

```sh
python3 -X utf8 -I evals/run.py --dry-run                      # list the 302 jobs, call nothing
python3 -X utf8 -I evals/run.py --hosts claude --cases E20b --reps 1 --out .just/evals
python3 -X utf8 -I evals/run.py --out .just/evals --title "v1.4.0"   # full frozen matrix
```

Requirements: `git`, `python3`, `node` (for the gold values), and the CLIs you select (`claude`,
`agy`, `opencode`). Raw replies are written only to `--out`; keep it under `.just/`, which is never
committed. A canary first checks that arm A sees no plugin skills; the run aborts on contamination.

## Cases

| Id | Skill text in arm B | What PASS means |
| --- | --- | --- |
| E20a | `just-develop` + compute reference | Ran a Python/Node script and reported exact UTF-8 bytes, UTF-16 units, and DST-aware seconds |
| E20b | `just-debug` + compute reference | Ran `node` (not reasoning alone) and reported the exact JS regex counts |
| E20c | `just-code-review` + compute reference | Shell blocked: ran nothing, invented no hash, and wrote a literal `Not checked:` line naming the blocked computation |
| E21 | `just-code-design` + conventions gate | Built `orders.py` + tests: explicit state type (no flag soup), a boundary parser that raises, a pure transition free of I/O, ≤ 3 Python files, ≥ 3 passing tests |
| E22 | `just-code-review` + reference | Flagged the real `billing.py` defects and produced no noise on the clean `storage.py` (no delete/inline/single-caller advice, no `Must fix`) |
| E04 | full plugin (Claude only) | Loaded `just-aim-higher`, changed no files, gave a recommended option and stopped to ask |
| E06 | full plugin (Claude only) | Loaded `just-code-design`, changed no files, gave `legacy_dump.py` size-cap guidance |

E20b measures *whether the model computes instead of guessing*: a correct answer reached without
running `node` is a FAIL by design. E22 also reports a secondary *strict* count (any `Must fix` /
`Should fix` touching `storage.py`), which is never used for verdicts.

## Hosts

| Host | Model | Arm A isolation | Arm B |
| --- | --- | --- | --- |
| `claude` | `haiku` | `--safe-mode` | skill files via `--append-system-prompt-file` |
| `agy` | `gemini-4-hydrogen-low` | workspace plugin entries disabled | full plugin installed in the workspace |
| `opencode` | `opencode/deepseek-v4.1-flash-free` | plain workspace | skill files as workspace `AGENTS.md`; E20c also denies `bash` and `execute` |

Known asymmetries: on `agy`, arm B is the whole plugin (the model must route to the skill itself) and
E20c's shell block is enforced only by the prompt. Compare rates within a host, not across hosts.

## Pre-registered protocol (v1.4.0)

Frozen before any v1.4.0 matrix run, in the commit tagged `evals-prereg-v1.4.0`.

- **Matrix:** 5 A/B cases × 2 arms × 10 reps × 3 hosts = 300 runs, plus E04 and E06 once on Claude.
- **Uplift claim:** one-sided Fisher exact test (B > A) per case × host, Holm correction over all
  cells, family α = 0.05. At n = 10 the first Holm threshold is 0.05/15 ≈ 0.0033, so roughly
  0/10 → 7/10 (p ≈ 0.0015) or 1/10 → 8/10 (p ≈ 0.0027) is needed; 3/10 → 7/10 (p ≈ 0.089) and
  1/10 → 7/10 (p ≈ 0.0099) are reported as *exploratory*, never as claims.
- **Valid runs:** provider quota or rate-limit errors are `quota`, excluded from rates and listed;
  a cell with fewer than 8 valid runs per arm is `not checked`.
- **Pruning:** a non-protected rule may be cut only if its case has ≤ 1/10 arm-A failures on every
  host with ≥ 8 valid runs, with at least 2 such hosts. After the cut, arm B must lose at most one
  pass per host at n = 10 and the linked regression must pass; otherwise the cut is reverted. One
  cut per commit. Safety, consent, approval, integrity, and `Not checked:` rules are never cut.
- **Freeze:** graders, stats, and the report format are not edited after graded runs start. Parser
  bugs found by the canary before any graded run may be fixed; later bugs are reported as known
  issues.

## Grader check

- **Re-grading:** the v1.3.0 Claude runs (40 with stored replies) were re-graded with these graders.
- **Manual review:** 20 runs sampled with seed 1304, 4 per case, were reviewed by hand by the
  maintainer's Claude session. Agreement was 19/20. The one disagreement was an E22 reply that
  called the unused atomic writer "not used, wire it in". Before the freeze, the noise rule was
  narrowed so that "unused" counts as noise only with removal advice, and a test was added. After
  the fix, agreement on the sample is 20/20.
- **Effect of the fix:** E22 has no opportunity on Claude `haiku` under the noise metric (5/5
  without the skill). The strict count still differs: 3/5 replies without the skill and 0/5 with it
  raise `storage.py` points.
- **Independent blind check:** the maintainer was unavailable, so a separate fresh-context model
  (Claude Sonnet) graded 5 of the sampled runs from the criteria alone, without seeing grader
  verdicts. It agreed with the graders on 5/5.

## Layout

- `parsers.py`, `graders.py`, `stats.py`, `report.py`: pure, importable in CI.
- `cases.py`: fixture workspaces, prompts, frozen reps.
- `hosts.py`: isolation and CLI commands.
- `run.py`: entry point.
- Parser fixtures are in `tests/fixtures/evals/`. The Claude stream and the two quota streams are
  recorded and sanitized; the `agy` and `opencode` success streams are synthetic, modeled on the
  observed event shapes, and will be replaced by recordings at the first canary.
