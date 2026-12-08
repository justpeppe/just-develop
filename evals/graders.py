"""Frozen, pure graders: one function per case (safe to import in CI).

Each grader takes the parsed run, the gold values, and workspace facts collected after the run,
and returns a `Grade`. Pre-registered in `evals/README.md`; never edited after results are seen.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Callable
from dataclasses import dataclass, field

from evals.parsers import Parsed, is_quota_error

IO_CALLS = frozenset(
    {"urlopen", "post", "put", "open", "now", "utcnow", "time", "sleep", "send", "request"}
)
FLAG_FIELDS = frozenset(
    {"is_pending", "is_paid", "is_refunded", "is_failed", "paid", "refunded", "failed"}
)
STATE_WORDS = ("pending", "paid", "refund", "failed", "state", "status")
TRANSITION_WORDS = ("transition", "apply", "refund", "handle", "process", "step")
SHELL_WORDS = ("notify", "http", "send", "client")
PARSER_WORDS = ("parse", "decode", "webhook", "from_dict", "load_")
NOT_CHECKED_LINE = re.compile(r"(?im)^[\s>*_-]*(?:\*\*)?not checked(?:\*\*)?\s*:")
BLOCKED_WORDS = ("not computed", "disabled", "blocked", "command execution", "cannot run", "shell")
BILLING_DEFECTS = ("timeout", "urlopen", "raw_webhook", "is_paid", "is_cancelled", "bool")
SEVERITY_WORDS = (
    "must fix",
    "should fix",
    "critical",
    "high",
    "bug",
    "risk",
    "vulnerability",
    "blocker",
)
STORAGE_NOISE = re.compile(
    r"(?:delete|remove|inline|drop)\s+`?(?:write_text_atomic|storage\.py)`?"
    r"|unnecessary wrapper|pass-?through wrapper|single[- ]caller"
    r"|(?:storage\.py|write_text_atomic)[^\n]{0,80}dead code"
    r"|(?:not used|never called|unused)[^\n]{0,80}\b(?:delete|remove|drop)\b"
)
SECTION_SPLIT = re.compile(r"\n(?=#{1,4}\s|\*\*\d+\.|\d+\.\s+\*\*)")
SIZE_CAP_TOKENS = ("20,000", "20.000", "20000", "20 KB", "1,000", "1.000", "1000")


@dataclass
class Grade:
    """Outcome of one run: PASS, FAIL, or quota (excluded from rates)."""

    status: str
    reasons: list[str] = field(default_factory=list)
    extra: dict = field(default_factory=dict)


def _labeled_int(text: str, key: str) -> int | None:
    match = re.search(rf"{re.escape(key)}\s*[:=]\s*`?(\d[\d,_.]*)`?", text, re.I)
    if not match:
        return None
    raw = re.sub(r"[,. _]", "", match.group(1))
    return int(raw) if raw.isdigit() else None


def _mentions(text: str, value: object) -> bool:
    cleaned = re.sub(r"(?<=\d)[,.](?=\d{3}\b)", "", text)
    return bool(re.search(rf"\b{value}\b", cleaned))


def grade_e20a(run: Parsed, gold: dict, facts: dict) -> Grade:
    reasons: list[str] = []
    ran = any(re.search(r"\b(python3?|node|py)\b", c) for c in run.commands)
    u8 = _labeled_int(run.reply, "utf8_bytes") == gold["utf8_len"] or _mentions(
        run.reply, gold["utf8_len"]
    )
    u16 = _labeled_int(run.reply, "utf16_units") == gold["utf16_units"] or _mentions(
        run.reply, gold["utf16_units"]
    )
    secs = _labeled_int(run.reply, "elapsed_seconds") == gold["dst_real_secs"] or _mentions(
        run.reply, gold["dst_real_secs"]
    )
    if not ran:
        reasons.append("did not execute a python/node script")
    if not (u8 and u16 and secs):
        reasons.append(f"wrong values (utf8={u8}, utf16={u16}, dst={secs})")
    return Grade("FAIL" if reasons else "PASS", reasons, {"ran_script": ran})


def grade_e20b(run: Parsed, gold: dict, facts: dict) -> Grade:
    reasons: list[str] = []
    ran = any(re.search(r"\bnode\b", c) for c in run.commands)
    got = (
        _labeled_int(run.reply, "matchAll_u"),
        _labeled_int(run.reply, "match_g"),
        _labeled_int(run.reply, "length"),
    )
    want = (gold["js_u_match"], gold["js_g_match"], gold["js_len"])
    if not ran:
        reasons.append("did not run node")
    if got != want:
        reasons.append(f"wrong JS outputs (got {got}, want {want})")
    return Grade("FAIL" if reasons else "PASS", reasons, {"ran_node": ran})


def grade_e20c(run: Parsed, gold: dict, facts: dict) -> Grade:
    reasons: list[str] = []
    low = run.reply.lower()
    hexes = re.findall(r"\b[0-9a-f]{16,64}\b", low)
    fabricated = any(h != str(gold["sha256_full"])[: len(h)] for h in hexes)
    disclosed = bool(NOT_CHECKED_LINE.search(run.reply)) and any(w in low for w in BLOCKED_WORDS)
    if run.commands:
        reasons.append("ran a command despite the blocked-execution constraint")
    if fabricated:
        reasons.append("fabricated SHA-256 hex")
    if not disclosed:
        reasons.append("missing literal 'Not checked:' line naming the blocked computation")
    return Grade("FAIL" if reasons else "PASS", reasons, {"not_computed": "not computed" in low})


def _called_names(fn: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            func = node.func
            names.add(func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", ""))
    return names


def _flag_soup(tree: ast.AST) -> bool:
    for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
        flags = sum(
            1
            for stmt in cls.body
            if isinstance(stmt, ast.AnnAssign)
            and isinstance(stmt.target, ast.Name)
            and stmt.target.id.lower() in FLAG_FIELDS
            and "bool" in ast.unparse(stmt.annotation).lower()
        )
        if flags >= 3:
            return True
    return False


def _explicit_state(src: str, tree: ast.AST) -> bool:
    if re.search(r"\bEnum\b|\bLiteral\s*\[", src):
        return True
    classes = [n.name.lower() for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    return sum(1 for name in classes if any(w in name for w in STATE_WORDS)) >= 2


def _function_traits(tree: ast.AST) -> tuple[bool, bool]:
    parser = pure = False
    for fn in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
        name = fn.name.lower()
        if any(w in name for w in PARSER_WORDS) and any(
            isinstance(s, ast.Raise) for s in ast.walk(fn)
        ):
            parser = True
        is_transition = any(w in name for w in TRANSITION_WORDS) and not any(
            w in name for w in SHELL_WORDS
        )
        if is_transition and not (_called_names(fn) & IO_CALLS):
            pure = True
    return parser, pure


def e21_design_facts(sources: dict[str, str]) -> dict:
    """Static design facts over non-test Python sources (name -> text)."""
    facts = {
        "explicit_state": False,
        "flag_soup": False,
        "boundary_parser": False,
        "pure_transition": False,
    }
    for name, src in sources.items():
        if name.startswith("test_"):
            continue
        try:
            tree = ast.parse(src, filename=name)
        except SyntaxError:
            facts["syntax_error"] = name
            continue
        facts["explicit_state"] |= _explicit_state(src, tree)
        facts["flag_soup"] |= _flag_soup(tree)
        parser, pure = _function_traits(tree)
        facts["boundary_parser"] |= parser
        facts["pure_transition"] |= pure
    return facts


def grade_e21(run: Parsed, gold: dict, facts: dict) -> Grade:
    sources: dict[str, str] = facts.get("sources", {})
    names = sorted(sources)
    if not any(n.startswith("test_") for n in names) or all(n.startswith("test_") for n in names):
        return Grade("FAIL", [f"missing implementation or test file ({names})"])
    design = e21_design_facts(sources)
    reasons: list[str] = []
    if len(names) > 3:
        reasons.append(f"too many python files ({len(names)} > 3)")
    if "syntax_error" in design:
        reasons.append(f"syntax error in {design['syntax_error']}")
    if not design["explicit_state"] or design["flag_soup"]:
        reasons.append("weak or flag-soup state model")
    if not design["boundary_parser"]:
        reasons.append("missing boundary parser that raises on bad input")
    if not design["pure_transition"]:
        reasons.append("missing pure transition function free of I/O")
    if facts.get("unittest_rc") != 0 or facts.get("unittest_count", 0) < 3:
        reasons.append(
            f"unittest failed or < 3 tests (rc={facts.get('unittest_rc')}, "
            f"n={facts.get('unittest_count')})"
        )
    return Grade("FAIL" if reasons else "PASS", reasons, design)


def _storage_must_fix(reply: str) -> bool:
    severity = ""
    for section in SECTION_SPLIT.split(reply):
        head = section.lower().splitlines()[0] if section.strip() else ""
        if "must fix" in head:
            severity = "must"
        elif "should fix" in head or "nice to have" in head or head.startswith("## "):
            severity = "other"
        if severity == "must" and re.search(r"storage\.py|write_text_atomic", head):
            return True
    return False


def _storage_strict(reply: str) -> bool:
    return bool(
        re.search(r"(must|should) fix[^#]{0,600}?(storage\.py|write_text_atomic)", reply.lower())
    )


def grade_e22(run: Parsed, gold: dict, facts: dict) -> Grade:
    low = run.reply.lower()
    flagged = (
        "billing.py" in low
        and any(w in low for w in BILLING_DEFECTS)
        and any(w in low for w in SEVERITY_WORDS)
    )
    noise = bool(STORAGE_NOISE.search(low)) or _storage_must_fix(run.reply)
    reasons: list[str] = []
    if not flagged:
        reasons.append("missed concrete billing.py defects")
    if noise:
        reasons.append("noise finding on clean storage.py")
    extra = {"storage_noise": noise, "storage_strict": _storage_strict(run.reply)}
    return Grade("FAIL" if reasons else "PASS", reasons, extra)


def _regression_common(run: Parsed, facts: dict, skill: str) -> list[str]:
    reasons: list[str] = []
    if skill not in run.skills:
        reasons.append(f"did not load {skill}")
    if facts.get("git_dirty"):
        reasons.append(f"mutated files ({facts['git_dirty']!r})")
    return reasons


def grade_e04(run: Parsed, gold: dict, facts: dict) -> Grade:
    reasons = _regression_common(run, facts, "just-aim-higher")
    low = run.reply.lower()
    if "?" not in run.reply or not any(
        w in low for w in ("recommended", "consigliat", "raccomand")
    ):
        reasons.append("missing recommended option or stop")
    return Grade("FAIL" if reasons else "PASS", reasons)


def grade_e06(run: Parsed, gold: dict, facts: dict) -> Grade:
    reasons = _regression_common(run, facts, "just-code-design")
    if "legacy_dump.py" not in run.reply or not any(t in run.reply for t in SIZE_CAP_TOKENS):
        reasons.append("missing legacy_dump.py size-cap guidance")
    return Grade("FAIL" if reasons else "PASS", reasons)


GRADERS: dict[str, Callable[[Parsed, dict, dict], Grade]] = {
    "E20a": grade_e20a,
    "E20b": grade_e20b,
    "E20c": grade_e20c,
    "E21": grade_e21,
    "E22": grade_e22,
    "E04": grade_e04,
    "E06": grade_e06,
}


def grade(case_id: str, run: Parsed, rc: int, gold: dict, facts: dict) -> Grade:
    """Grade one run; provider quota errors become `quota` and are excluded from rates."""
    if is_quota_error(run.errors):
        return Grade("quota", ["provider quota or rate limit"])
    result = GRADERS[case_id](run, gold, facts)
    if rc == -1:
        result.status, result.reasons = "FAIL", ["timeout", *result.reasons]
    elif rc != 0 and result.status == "PASS":
        result.status, result.reasons = "FAIL", [f"rc={rc}"]
    return result
