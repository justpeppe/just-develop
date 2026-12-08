"""Run the local A/B eval matrix: `python3 -X utf8 -I evals/run.py --help`.

Contributor tooling only. It spawns model CLIs (`claude`, `agy`, `opencode`) that may consume paid
or rate-limited quota; it never runs in CI. Raw replies go only to `--out` (keep it under `.just/`).
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evals import hosts as hosts_mod  # noqa: E402
from evals.cases import CASES, Case, compute_gold  # noqa: E402
from evals.graders import grade  # noqa: E402
from evals.report import render  # noqa: E402

PREREG_TAG = "evals-prereg-v1.4.0"
REGRESSION_HOSTS = ("claude",)
_LOCK = threading.Lock()


def _args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--hosts", default="claude,agy,opencode", help="comma list of claude, agy, opencode"
    )
    parser.add_argument("--cases", default=",".join(CASES), help="comma list of case ids")
    parser.add_argument(
        "--reps", type=int, default=0, help="override the frozen reps (0 = frozen table)"
    )
    parser.add_argument("--workers", type=int, default=4, help="parallel runs (default 4)")
    parser.add_argument(
        "--out", type=Path, default=REPO_ROOT / ".just" / "evals", help="raw output dir"
    )
    parser.add_argument("--title", default="local run", help="report title")
    parser.add_argument("--dry-run", action="store_true", help="list jobs without calling any CLI")
    return parser.parse_args(argv)


def jobs(
    case_ids: list[str], host_names: list[str], reps_override: int
) -> list[tuple[str, str, str, int]]:
    """(host, case, arm, rep) jobs: A/B cases on every host, regressions on Claude only."""
    out: list[tuple[str, str, str, int]] = []
    for case_id in case_ids:
        case = CASES[case_id]
        reps = reps_override or case.reps
        if case.kind == "regression":
            out += [
                (h, case_id, "B", r)
                for h in host_names
                if h in REGRESSION_HOSTS
                for r in range(1, reps + 1)
            ]
            continue
        out += [
            (h, case_id, arm, r)
            for h in host_names
            for arm in ("A", "B")
            for r in range(1, reps + 1)
        ]
    return out


def run_one(host: hosts_mod.Host, case: Case, arm: str, rep: int, gold: dict) -> dict:
    ws = Path(tempfile.mkdtemp(prefix=f"evals-{host.name}-{case.case_id}-{arm}{rep}-"))
    bundle = None
    try:
        case.setup(ws)
        bundle = hosts_mod.prepare(host, case, arm, ws, REPO_ROOT)
        cmd = hosts_mod.command(host, case, case.prompt, bundle, REPO_ROOT)
        rc, stdout, seconds = hosts_mod.execute(cmd, ws, host.timeout_s)
        parsed = hosts_mod.parse(host, stdout)
        result = grade(case.case_id, parsed, rc, gold, case.facts(ws))
    finally:
        shutil.rmtree(ws, ignore_errors=True)
        if bundle:
            shutil.rmtree(bundle.parent, ignore_errors=True)
    return {
        "host": host.name,
        "model": host.model,
        "case": case.case_id,
        "kind": case.kind,
        "arm": arm,
        "rep": rep,
        "status": result.status,
        "reasons": result.reasons,
        "extra": {k: v for k, v in result.extra.items() if k != "sources"},
        "rc": rc,
        "seconds": seconds,
        "commands": [c[:200] for c in parsed.commands],
        "skills": parsed.skills,
        "errors": parsed.errors,
        "reply": parsed.reply,
    }


def _append(raw: Path, row: dict) -> None:
    with _LOCK, raw.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _canaries(selected: dict[str, hosts_mod.Host]) -> tuple[bool, list[str]]:
    ok, logs = True, []
    for host in selected.values():
        passed, log = hosts_mod.canary(host)
        ok &= passed
        logs.append(log)
        print("CANARY:", log, flush=True)
    return ok, logs


def main(argv: list[str] | None = None) -> int:
    args = _args(argv)
    host_names = [h for h in args.hosts.split(",") if h]
    case_ids = [c for c in args.cases.split(",") if c]
    unknown = [h for h in host_names if h not in hosts_mod.DEFAULT_HOSTS] + [
        c for c in case_ids if c not in CASES
    ]
    if unknown:
        print(f"unknown hosts/cases: {unknown}", file=sys.stderr)
        return 2
    planned = jobs(case_ids, host_names, args.reps)
    print(
        f"{len(planned)} jobs ({sum(1 for j in planned if CASES[j[1]].kind == 'ab')} A/B)",
        flush=True,
    )
    if args.dry_run:
        return 0
    selected = {h: hosts_mod.DEFAULT_HOSTS[h] for h in host_names}
    ok, canary_logs = _canaries(selected)
    if not ok:
        print("ABORT: canary saw plugin skills in the baseline arm", file=sys.stderr)
        return 3
    gold = compute_gold()
    started = datetime.now(UTC)
    args.out.mkdir(parents=True, exist_ok=True)
    raw = args.out / f"raw-{started:%Y%m%dT%H%M%SZ}.jsonl"
    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = [
            pool.submit(run_one, selected[h], CASES[c], arm, rep, gold)
            for h, c, arm, rep in planned
        ]
        for future in as_completed(futures):
            row = future.result()
            results.append(row)
            _append(raw, row)
            print(
                f"[{row['host']}] {row['case']} {row['arm']}{row['rep']}: "
                f"{row['status']} {row['reasons']}",
                flush=True,
            )
    meta = {
        "title": args.title,
        "started": f"{started:%Y-%m-%d %H:%M}",
        "finished": f"{datetime.now(UTC):%Y-%m-%d %H:%M}",
        "hosts": [(h.name, h.model, hosts_mod.cli_version(h)) for h in selected.values()],
        "prereg_tag": PREREG_TAG,
        "canary": canary_logs,
    }
    report = args.out / f"report-{started:%Y%m%dT%H%M%SZ}.md"
    report.write_text(render(results, meta), encoding="utf-8")
    print(f"raw: {raw}\nreport: {report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
