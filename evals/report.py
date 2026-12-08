"""Sanitized Markdown report writer (pure; safe to import in CI). Frozen before results are seen."""

from __future__ import annotations

import re
from collections import Counter

from evals.stats import FAMILY_ALPHA, fisher_one_sided, holm

MIN_VALID = 8
HOME_PATH = re.compile(r"(?:/(?:Users|home)/|[A-Za-z]:[\\/]Users[\\/])[^\s'\"]*")


def sanitize(text: str) -> str:
    """Strip home-directory paths from grader reasons before publishing."""
    return HOME_PATH.sub("<path>", text)


def _cell(rows: list[dict]) -> dict:
    counts = Counter(r["status"] for r in rows)
    valid = counts["PASS"] + counts["FAIL"]
    reasons = Counter(
        sanitize(reason) for r in rows if r["status"] == "FAIL" for reason in r["reasons"]
    )
    return {
        "pass": counts["PASS"],
        "valid": valid,
        "quota": counts["quota"],
        "top_reason": reasons.most_common(1),
    }


def _rate(cell: dict) -> str:
    if not cell["valid"]:
        return "—"
    return f"{cell['pass']}/{cell['valid']} ({cell['pass'] / cell['valid']:.0%})"


def summarize(results: list[dict]) -> list[dict]:
    """One row per (case, host) for A/B runs, with Fisher p and Holm decision."""
    keys = sorted({(r["case"], r["host"]) for r in results if r["kind"] == "ab"})
    rows: list[dict] = []
    for case, host in keys:
        a = _cell([r for r in results if (r["case"], r["host"], r["arm"]) == (case, host, "A")])
        b = _cell([r for r in results if (r["case"], r["host"], r["arm"]) == (case, host, "B")])
        p = fisher_one_sided(a["pass"], a["valid"], b["pass"], b["valid"])
        rows.append({"case": case, "host": host, "a": a, "b": b, "p": p})
    rejected = holm({f"{r['case']}/{r['host']}": r["p"] for r in rows})
    for row in rows:
        enough = min(row["a"]["valid"], row["b"]["valid"]) >= MIN_VALID
        if not enough:
            row["verdict"] = "not checked (too few valid runs)"
        elif rejected[f"{row['case']}/{row['host']}"]:
            row["verdict"] = "uplift (Holm-significant)"
        elif row["b"]["pass"] != row["a"]["pass"]:
            row["verdict"] = "exploratory"
        else:
            row["verdict"] = "no difference"
    return rows


def _failure_note(row: dict) -> str:
    notes = []
    for arm in ("a", "b"):
        top = row[arm]["top_reason"]
        if top:
            notes.append(f"{arm.upper()}: {top[0][0]} (×{top[0][1]})")
    return "; ".join(notes) or "—"


def _ab_table(rows: list[dict]) -> list[str]:
    lines = [
        "| Case | Host | A (no skill) | B (skill) | Opportunity | "
        "Uplift | Fisher p | Verdict | Quota excluded | Top failure |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        a, b = row["a"], row["b"]
        opp = f"{1 - a['pass'] / a['valid']:.0%}" if a["valid"] else "—"
        up = (
            f"{b['pass'] / b['valid'] - a['pass'] / a['valid']:+.0%}"
            if a["valid"] and b["valid"]
            else "—"
        )
        lines.append(
            f"| `{row['case']}` | `{row['host']}` | {_rate(a)} "
            f"| {_rate(b)} | {opp} | {up} | {row['p']:.4f} "
            f"| {row['verdict']} | A={a['quota']}, B={b['quota']} | {_failure_note(row)} |"
        )
    return lines


def _regression_table(results: list[dict]) -> list[str]:
    regs = sorted(
        (r for r in results if r["kind"] == "regression"), key=lambda r: (r["case"], r["host"])
    )
    if not regs:
        return []
    lines = [
        "",
        "## Full-plugin regressions",
        "",
        "| Case | Host | Status | Reasons |",
        "| --- | --- | --- | --- |",
    ]
    for r in regs:
        reasons = "; ".join(sanitize(x) for x in r["reasons"]) or "ok"
        lines.append(f"| `{r['case']}` | `{r['host']}` | {r['status']} | {reasons} |")
    return lines


def render(results: list[dict], meta: dict) -> str:
    """Full report: metadata, A/B table, regressions, and the Not checked footer."""
    rows = summarize(results)
    hosts = ", ".join(f"`{h}` (`{m}`, CLI `{v}`)" for h, m, v in meta.get("hosts", []))
    lines = [
        f"# Eval results — {meta.get('title', 'run')}",
        "",
        f"- **Dates (UTC):** {meta.get('started', '?')} → {meta.get('finished', '?')}",
        f"- **Hosts:** {hosts}",
        "- **Protocol:** pre-registered in `evals/README.md` "
        f"(tag `{meta.get('prereg_tag', '?')}`); "
        f"family α = {FAMILY_ALPHA} with Holm over {len(rows)} "
        f"tests; a cell needs ≥ {MIN_VALID} valid runs per arm.",
        f"- **Canary:** {'; '.join(sanitize(c) for c in meta.get('canary', [])) or '—'}",
        "",
        "## A/B results",
        "",
        *_ab_table(rows),
        *_regression_table(results),
    ]
    missing = [f"{r['case']}/{r['host']}" for r in rows if r["verdict"].startswith("not checked")]
    lines += ["", f"Not checked: {', '.join(missing) if missing else 'none'}"]
    return "\n".join(lines) + "\n"
