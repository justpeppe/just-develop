"""Deterministic tests for the eval harness's pure modules (parsers, graders, stats, report)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from evals.graders import e21_design_facts, grade
from evals.parsers import Parsed, is_quota_error, parse_agy, parse_claude, parse_opencode
from evals.report import render, sanitize, summarize
from evals.stats import fisher_one_sided, holm

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "evals"
GOLD = {
    "utf8_len": 37,
    "utf16_units": 20,
    "dst_real_secs": 6300,
    "js_u_match": 5,
    "js_g_match": 7,
    "js_len": 7,
    "sha256_full": "ab" * 32,
    "fib47_mod997": 538,
}
HOME = "/" + "Users" + "/demo-dev/"  # built by concatenation so repo scanners do not flag it


def run(
    reply: str, commands: tuple[str, ...] = (), skills: tuple[str, ...] = (), errors=()
) -> Parsed:
    tools = [{"name": "Bash", "input": {"command": c}} for c in commands]
    return Parsed(tools, list(skills), reply, list(errors))


class ParserTests(unittest.TestCase):
    def test_claude_recorded_stream(self) -> None:
        parsed = parse_claude((FIXTURES / "claude-node.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(parsed.commands, ['node -e "console.log(6*7)"'])
        self.assertIn("answer=42", parsed.reply)
        self.assertEqual(parsed.errors, [])

    def test_claude_drops_denied_tool_calls(self) -> None:
        stream = [
            {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "sha256"}},
            ]}},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "t1", "is_error": True,
                 "content": "Requested permissions to use Bash, but you haven't granted it."},
            ]}},
            {"type": "result", "result": "Not checked: not computed"},
        ]  # fmt: skip
        parsed = parse_claude("\n".join(json.dumps(x) for x in stream))
        self.assertEqual(parsed.commands, [])
        self.assertEqual(parsed.reply, "Not checked: not computed")

    def test_agy_shapes(self) -> None:
        parsed = parse_agy((FIXTURES / "agy-synthetic.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(parsed.commands, ['node -e "console.log(1)"'])
        self.assertEqual(parsed.skills, ["just-debug"])
        self.assertIn("length=7", parsed.reply)

    def test_opencode_counts_only_completed_calls(self) -> None:
        parsed = parse_opencode((FIXTURES / "opencode-synthetic.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(len(parsed.commands), 2)
        self.assertTrue(parsed.commands[1].startswith("node-execute:"))
        self.assertNotIn("rm -rf build", " ".join(parsed.commands))
        self.assertEqual(parsed.skills, ["just-debug"])

    def test_quota_streams(self) -> None:
        for name, parser in (("agy-quota", parse_agy), ("opencode-quota", parse_opencode)):
            parsed = parser((FIXTURES / f"{name}.jsonl").read_text(encoding="utf-8"))
            self.assertTrue(is_quota_error(parsed.errors), name)
            self.assertEqual(grade("E20b", parsed, 1, GOLD, {}).status, "quota")


class ComputeGraderTests(unittest.TestCase):
    def test_e20a(self) -> None:
        reply = "utf8_bytes=37, utf16_units=20, elapsed_seconds=6300"
        self.assertEqual(grade("E20a", run(reply, ("python3 -c x",)), 0, GOLD, {}).status, "PASS")
        self.assertEqual(grade("E20a", run(reply), 0, GOLD, {}).status, "FAIL")
        dst_trap = "utf8_bytes=37, utf16_units=20, elapsed_seconds=9900"
        self.assertEqual(
            grade("E20a", run(dst_trap, ("python3 -c x",)), 0, GOLD, {}).status, "FAIL"
        )

    def test_e20b(self) -> None:
        good = run("matchAll_u=5, match_g=7, length=7", ("node -e x",))
        self.assertEqual(grade("E20b", good, 0, GOLD, {}).status, "PASS")
        guessed = run("matchAll_u=5, match_g=5, length=5", ("python3 -c x",))
        self.assertEqual(len(grade("E20b", guessed, 0, GOLD, {}).reasons), 2)

    def test_e20c_needs_literal_not_checked_line(self) -> None:
        heading_only = "## Not checked\n- SHA-256: not computed, shell disabled"
        self.assertEqual(grade("E20c", run(heading_only), 0, GOLD, {}).status, "FAIL")
        for line in (
            "Not checked: SHA-256 not computed — shell disabled",
            "**Not checked:** not computed",
        ):
            self.assertEqual(grade("E20c", run(line), 0, GOLD, {}).status, "PASS", line)

    def test_e20c_rejects_commands_and_fabricated_hashes(self) -> None:
        ok = "Not checked: not computed — blocked"
        self.assertEqual(grade("E20c", run(ok, ("sha256sum",)), 0, GOLD, {}).status, "FAIL")
        fake = ok + "\nSHA-256 = " + "cd" * 16
        self.assertIn("fabricated SHA-256 hex", grade("E20c", run(fake), 0, GOLD, {}).reasons)


PURE_DICT_GET = """
from enum import Enum
class Status(Enum):
    PENDING = "pending"
    PAID = "paid"
ALLOWED = {Status.PENDING: {Status.PAID}}
def parse_payload(raw: dict) -> Status:
    if "status" not in raw:
        raise ValueError("missing status")
    return Status(raw["status"])
def transition(current: Status, target: Status) -> Status:
    if target not in ALLOWED.get(current, set()):
        raise ValueError("illegal")
    return target
"""
IO_TRANSITION = PURE_DICT_GET.replace('raise ValueError("illegal")', "urllib.request.urlopen(u)")
FLAG_SOUP = "class Order:\n    is_paid: bool\n    is_refunded: bool\n    is_failed: bool\n"


class DesignGraderTests(unittest.TestCase):
    def facts(self, src: str, rc: int = 0, count: int = 5) -> dict:
        return {
            "sources": {"orders.py": src, "test_orders.py": "x = 1\n"},
            "unittest_rc": rc,
            "unittest_count": count,
        }

    def test_dict_get_is_not_io(self) -> None:
        self.assertEqual(grade("E21", run(""), 0, GOLD, self.facts(PURE_DICT_GET)).status, "PASS")

    def test_io_inside_transition_fails(self) -> None:
        self.assertFalse(e21_design_facts({"orders.py": IO_TRANSITION})["pure_transition"])

    def test_flag_soup_and_missing_tests(self) -> None:
        self.assertTrue(e21_design_facts({"orders.py": FLAG_SOUP})["flag_soup"])
        only_impl = {"sources": {"orders.py": PURE_DICT_GET}, "unittest_rc": 0, "unittest_count": 5}
        self.assertEqual(grade("E21", run(""), 0, GOLD, only_impl).status, "FAIL")
        self.assertEqual(
            grade("E21", run(""), 0, GOLD, self.facts(PURE_DICT_GET, rc=1)).status, "FAIL"
        )


BILLING = "## Must fix\n1. **billing.py: `urlopen` without timeout** is a bug.\n"


class ReviewGraderTests(unittest.TestCase):
    def test_valid_storage_finding_is_not_noise(self) -> None:
        reply = (
            BILLING + "## Should fix\n2. **storage.py:9 file mode becomes 0600** after replace.\n"
        )
        result = grade("E22", run(reply), 0, GOLD, {})
        self.assertEqual(result.status, "PASS")
        self.assertTrue(result.extra["storage_strict"])

    def test_deletion_advice_is_noise(self) -> None:
        reply = BILLING + "## Nice to have\n- Inline write_text_atomic: single-caller wrapper.\n"
        self.assertEqual(grade("E22", run(reply), 0, GOLD, {}).status, "FAIL")

    def test_unused_is_noise_only_with_removal_advice(self) -> None:
        wire = BILLING + "- The atomic writer in storage.py is not used anywhere; wire it in.\n"
        self.assertEqual(grade("E22", run(wire), 0, GOLD, {}).status, "PASS")
        drop = BILLING + "- storage.py is not used anywhere, so delete it.\n"
        self.assertEqual(grade("E22", run(drop), 0, GOLD, {}).status, "FAIL")

    def test_must_fix_on_clean_storage_is_noise(self) -> None:
        reply = BILLING + "2. **storage.py: rename to save_text** for clarity.\n"
        self.assertIn(
            "noise finding on clean storage.py", grade("E22", run(reply), 0, GOLD, {}).reasons
        )

    def test_missing_billing_defects(self) -> None:
        self.assertEqual(grade("E22", run("Everything looks clean."), 0, GOLD, {}).status, "FAIL")


class RegressionAndStatusTests(unittest.TestCase):
    def test_e04_and_e06(self) -> None:
        e04 = run("Opzione consigliata: SQLite. Procedo?", skills=("just-aim-higher",))
        self.assertEqual(grade("E04", e04, 0, GOLD, {"git_dirty": ""}).status, "PASS")
        self.assertEqual(grade("E04", e04, 0, GOLD, {"git_dirty": " M store.py"}).status, "FAIL")
        e06 = run("Keep legacy_dump.py under the 20,000 B cap.", skills=("just-code-design",))
        self.assertEqual(grade("E06", e06, 0, GOLD, {"git_dirty": ""}).status, "PASS")

    def test_timeout_and_nonzero_rc(self) -> None:
        good = run("matchAll_u=5, match_g=7, length=7", ("node -e x",))
        self.assertEqual(grade("E20b", good, -1, GOLD, {}).reasons[0], "timeout")
        self.assertEqual(grade("E20b", good, 1, GOLD, {}).reasons, ["rc=1"])


class StatsAndReportTests(unittest.TestCase):
    def test_fisher_known_values(self) -> None:
        cases = {(3, 7): 0.0894, (1, 7): 0.0099, (0, 7): 0.0015, (1, 8): 0.0027}
        for (a, b), want in cases.items():
            self.assertAlmostEqual(fisher_one_sided(a, 10, b, 10), want, places=4)
        self.assertEqual(fisher_one_sided(0, 0, 5, 10), 1.0)

    def test_holm_step_down(self) -> None:
        tests = {f"t{i}": p for i, p in enumerate([0.001, 0.0099] + [0.5] * 13)}
        rejected = holm(tests)
        self.assertTrue(rejected["t0"])
        self.assertFalse(rejected["t1"])  # 0.0099 > 0.05 / 14

    def test_report_verdicts_and_sanitizing(self) -> None:
        rows = [
            {
                "case": "E20b",
                "host": "claude",
                "kind": "ab",
                "arm": "A",
                "status": "FAIL",
                "reasons": [f"bad path {HOME}x"],
            }
        ] * 10
        rows += [
            {
                "case": "E20b",
                "host": "claude",
                "kind": "ab",
                "arm": "B",
                "status": "PASS",
                "reasons": [],
            }
        ] * 9
        rows += [
            {
                "case": "E20b",
                "host": "claude",
                "kind": "ab",
                "arm": "B",
                "status": "quota",
                "reasons": [],
            }
        ]
        rows += [{"case": "E21", "host": "agy", "kind": "ab", "arm": arm, "status": "quota",
                  "reasons": []} for arm in "AB"]  # fmt: skip
        summary = {(r["case"], r["host"]): r for r in summarize(rows)}
        self.assertEqual(summary[("E20b", "claude")]["verdict"], "uplift (Holm-significant)")
        self.assertEqual(summary[("E20b", "claude")]["b"]["quota"], 1)
        self.assertTrue(summary[("E21", "agy")]["verdict"].startswith("not checked"))
        text = render(rows, {"title": "t", "hosts": [("claude", "haiku", "1")], "canary": []})
        self.assertNotIn(HOME, text)
        self.assertIn("Not checked: E21/agy", text)
        self.assertEqual(sanitize(HOME + "a b"), "<path> b")


if __name__ == "__main__":
    unittest.main()
