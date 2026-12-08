# Compute with short scripts

Reference for `just-develop`. When a check depends on exact computation instead of intuition, run a tiny read-only script rather than eyeballing the result.

## When to compute (threshold)

- Skip scripts for trivial single-step mental sums.
- Run a short read-only script for multi-step arithmetic, byte/unit/token budgets, date/timezone/DST intervals, regex matching or backtracking, JSON/YAML schema sizes, hash/encoding checks, combinatorics, or local timing benchmarks.

## Read-only and bounded safety

- Scripts must remain strictly read-only: make no network calls, write no repository files, and run no package installs or syncs without explicit user approval.
- Place any multi-line scratch script outside the repository (or use stdin).
- Enforce a short timeout to guard against catastrophic regex backtracking or runaway loops.
- Running Python without `-I` or importing repository code executes that code: in code review or untrusted checkouts, never import the reviewed code.

## Portable execution order

1. **Target language runtime:** Use the target language's own runtime when checking language-specific semantics (for example `node -e` for JavaScript `RegExp`, UTF-16 `.length`, `Date`/`Intl`, or JSON behavior — never assume Python `re` matches JS).
2. **Python stdlib-only:** On POSIX run `python3 -X utf8 -I`; on Windows run `py -3 -X utf8 -I` (or `python -X utf8 -I` fallback). `-I` drops the script/CWD path, `PYTHON*` environment variables, and user `site-packages` so CWD files are not accidentally imported.
3. **Existing project environment:** When project packages are genuinely required on trusted code, invoke the existing interpreter directly (`.venv/bin/python`, Windows `.venv\Scripts\python.exe`), or `uv run --no-sync` only if that environment already exists (calling `.venv/bin/python -I` keeps that venv's `site-packages` on `sys.path`; setting `VIRTUAL_ENV` alone does not select it for bare `python3`). Never install, sync, or download packages unasked.

## Quoting and stdin rules

- On POSIX pass multi-line scripts with single-quoted heredoc delimiter (`python3 -X utf8 -I - <<'EOF'`).
- On PowerShell pipe a single-quoted here-string (`@'...'@ | py -3 -X utf8 -I -`).
- When the script arrives on stdin, pass data via argv or a file (not stdin). Never pass untrusted input through `eval` or unquoted shell interpolation.

## Precision, units, and blocked fallback

- **String/size units:** Name the exact unit measured — UTF-8 bytes, Unicode code points, UTF-16 code units, or grapheme clusters.
- **Exact decimals:** Use integers or `Decimal` for money and base-10 financials.
- **Time zones:** Name the explicit IANA zone (e.g., `Europe/Rome`, `UTC`). On Windows Python lacking `tzdata`, report the missing zone database instead of installing packages.
- **Benchmarks:** Repeat runs and report spread (min/median/max); never benchmark against production.
- **Blocked fallback:** If execution is blocked by sandbox restrictions, permissions, or a missing runtime/database, never estimate silently — report `Not checked: not computed — <reason>` (and in review outputs, merge `not computed — <reason>` into the single `Not checked:` footer).
