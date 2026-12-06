"""Live execution tests for inline Python snippets in just-rewind and just-handoff."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
REWIND_SKILL = REPO_ROOT / "skills" / "just-rewind" / "SKILL.md"
HANDOFF_SKILL = REPO_ROOT / "skills" / "just-handoff" / "SKILL.md"
REWIND_SNIPPET_RE = re.compile(
    r"```sh\npython3 -X utf8 -I -c '\n(.*?)\n' path/to/session\.jsonl\n```",
    re.DOTALL,
)
HANDOFF_SNIPPET_RE = re.compile(
    r"```sh\npython3 -X utf8 -I -c '\n(.*?)\n' path/to/handoff\.md\n```",
    re.DOTALL,
)


def _extract_snippet(skill_path: Path, pattern: re.Pattern[str]) -> str:
    text = skill_path.read_text(encoding="utf-8")
    match = pattern.search(text)
    if match is None:
        raise AssertionError(f"Could not extract Python snippet from {skill_path}")
    code = match.group(1)
    if "'" in code:
        raise AssertionError(f"Single quote found inside shell-quoted snippet of {skill_path}")
    return code


def _run_snippet(code: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-X", "utf8", "-I", "-c", code, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class RewindAndHandoffFilterTests(unittest.TestCase):
    """Exercise the real embedded Python snippets against realistic logs and handoff notes."""

    def _build_synthetic_jsonl(self, target: Path) -> None:
        unix_note = "/" + "Users" + "/alice/secret/notes.md"
        win_escaped = "C:" + "\\" + "Users" + "\\" + "bob" + "\\" + "secret" + "\\" + "creds.txt"
        aws_key = "AKIA" + "0123456789ABCDEFWXYZ"
        gh_tok = "ghp_" + ("A1b2C3d4E5" * 4) + "TAIL67"
        sk_tok = "sk-" + ("z9y8x7w6" * 3)
        slack_tok = "xoxb-" + "1234567890-abcdef"
        pem_hdr = "-----" + "BEGIN RSA " + "PRIVATE KEY-----"
        records = [
            {"type": "user", "text": "\u00e9" * 340},
            {"type": "tool_result", "is_error": True, "content": "Error: missing file"},
            {"type": "tool_result", "is_error": True, "content": "Error: permission denied"},
            {"type": "tool_use", "name": "Read", "input": {"file_path": unix_note}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": unix_note}},
            {"type": "tool_use", "name": "Read", "input": {"file_path": win_escaped}},
            {"type": "tool_result", "content": f"aws={aws_key} gh={gh_tok}"},
            {"type": "tool_result", "content": f"sk={sk_tok} slack={slack_tok}"},
            {"type": "tool_result", "content": pem_hdr},
        ]
        target.write_text(
            "\n".join(json.dumps(item, ensure_ascii=False) for item in records) + "\n",
            encoding="utf-8",
        )

    def test_rewind_filter_redacts_caps_and_summarizes(self) -> None:
        code = _extract_snippet(REWIND_SKILL, REWIND_SNIPPET_RE)
        with tempfile.TemporaryDirectory() as td:
            jsonl_path = Path(td) / "synthetic.jsonl"
            self._build_synthetic_jsonl(jsonl_path)
            proc = _run_snippet(code, str(jsonl_path))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            lines = proc.stdout.splitlines()
            self.assertTrue(lines[-1].startswith("SUMMARY "), lines[-1])
            record_lines = lines[:-1]
            self.assertEqual(len(record_lines), 9)
            self.assertTrue(record_lines[0].endswith("..."), record_lines[0])
            for record_line in record_lines:
                self.assertLessEqual(len(record_line.encode("utf-8")), 500, record_line)
            for forbidden in (
                "Users",
                "alice",
                "bob",
                "WXYZ",
                "TAIL67",
                "AKIA",
                "ghp_",
                "sk-",
                "xoxb-",
                "PRIVATE KEY",
            ):
                self.assertNotIn(forbidden, proc.stdout)
            self.assertIn("lines=9", lines[-1])
            self.assertIn("errors=2", lines[-1])
            self.assertIn("<redacted-home>/secret/notes.md x2", lines[-1])
            match = re.search(r"largest=(\d+)B", lines[-1])
            self.assertIsNotNone(match)
            self.assertGreaterEqual(int(match.group(1)), 650)

            limited = _run_snippet(code, str(jsonl_path), "3")
            self.assertEqual(limited.returncode, 0, limited.stderr)
            limited_lines = limited.stdout.splitlines()
            self.assertIn("... 6 more records suppressed", limited_lines)
            self.assertIn("lines=9 errors=2", limited_lines[-1])

    def test_rewind_filter_handles_multi_client_transcript_schemas(self) -> None:
        code = _extract_snippet(REWIND_SKILL, REWIND_SNIPPET_RE)
        claude_path = "/" + "Users" + "/dev1/repo/mod.py"
        ag_path = "/" + "Users" + "/dev2/ag/app.py"
        codex_path = "C:" + "\\" + "Users" + "\\" + "dev3" + "\\" + "codex" + "\\" + "run.py"
        oc_path = "/" + "home" + "/dev4/oc/main.ts"
        gem_path = "/" + "Users" + "/dev5/gem/index.js"
        lines = [
            json.dumps({"type": "tool_result", "is_error": True, "file_path": claude_path}),
            json.dumps({"exitCode": 1, "content": "command failed"}),
            json.dumps({"type": "GENERIC", "status": "ERROR", "Path": f'"{ag_path}"'}),
            json.dumps(
                {"type": "GENERIC", "status": "DONE", "error": None, "Path": f'"{ag_path}"'}
            ),
            json.dumps({"status": "DONE", "error": "", "exit_code": 0, "nested": {"error": {}}}),
            json.dumps({"exit_code": 2, "path": codex_path}),
            json.dumps({"status": "failed", "filePath": oc_path}),
            json.dumps({"status": "completed", "filePath": oc_path}),
            json.dumps({"status": "error", "file_path": gem_path}, indent=2),
        ]
        with tempfile.TemporaryDirectory() as td:
            log_file = Path(td) / "multi.jsonl"
            log_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
            proc = _run_snippet(code, str(log_file))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            for forbidden in ("dev1", "dev2", "dev3", "dev4", "dev5", "Users"):
                self.assertNotIn(forbidden, proc.stdout)
            summary = proc.stdout.splitlines()[-1]
            self.assertIn("errors=6", summary, summary)
            self.assertIn("<redacted-home>/ag/app.py x2", summary, summary)
            self.assertIn("<redacted-home>/oc/main.ts x2", summary, summary)

    def test_handoff_verify_snippet_accepts_clean_and_rejects_dirty(self) -> None:
        code = _extract_snippet(HANDOFF_SKILL, HANDOFF_SNIPPET_RE)
        with tempfile.TemporaryDirectory() as td:
            clean_file = Path(td) / "clean.md"
            clean_file.write_text(
                "# Handoff\n- Path: <home-dir>/repo/src.py:12\n- Secret: <redacted>\n",
                encoding="utf-8",
            )
            clean_proc = _run_snippet(code, str(clean_file))
            self.assertEqual(clean_proc.returncode, 0, clean_proc.stderr)
            self.assertEqual(clean_proc.stdout.strip(), "clean")

            dirty_file = Path(td) / "dirty.md"
            dirty_tok = "ghp_" + ("B" * 40)
            dirty_path = "C:" + "\\" + "Users" + "\\" + "bob" + "\\" + "repo.txt"
            dirty_file.write_text(f"token={dirty_tok}\npath={dirty_path}\n", encoding="utf-8")
            dirty_proc = _run_snippet(code, str(dirty_file))
            self.assertEqual(dirty_proc.returncode, 1)
            self.assertIn("line 1: matched github-token", dirty_proc.stdout)
            self.assertIn("line 2: matched home-path", dirty_proc.stdout)


if __name__ == "__main__":
    unittest.main()
