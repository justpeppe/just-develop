"""Tests for tests/package_tools.py and tests/repo_checks.py, with negative fixtures."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

import package_tools as vp  # noqa: E402


def frontmatter(body: str) -> str:
    """Wrap frontmatter body text in canonical delimiters."""
    return f"---\n{body}\n---\n"


def write_openai(skill_dir: Path, policy: str | None = None) -> None:
    """Write a minimal agents/openai.yaml adapter."""
    lines = ["interface:", '  display_name: "Demo"', '  short_description: "Demo skill"']
    if policy is not None:
        lines.extend(["policy:", f"  allow_implicit_invocation: {policy}"])
    agents = skill_dir / "agents"
    agents.mkdir(parents=True, exist_ok=True)
    (agents / "openai.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_skill(
    root: Path,
    name: str,
    description: str,
    *,
    manual: bool = False,
    guard: bool = True,
    policy: str | None = None,
    body: str = "",
) -> Path:
    """Create a skill folder with adapter and optional guard text."""
    skill_dir = root / "skills" / name
    skill_dir.mkdir(parents=True)
    lines = ["---", f"name: {name}"]
    if manual:
        lines.append("disable-model-invocation: true")
    lines.append(f'description: "{description}"')
    lines.extend(["---", ""])
    if manual and guard:
        lines.extend([vp.MANUAL_GUARD, ""])
    if body:
        lines.append(body)
    (skill_dir / "SKILL.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    write_openai(skill_dir, policy)
    return skill_dir


class FrontmatterTests(unittest.TestCase):
    """Exercise the closed frontmatter grammar directly."""

    def test_parses_booleans_and_escaped_quotes(self) -> None:
        text = frontmatter(
            'name: just-ask\ndisable-model-invocation: true\ndescription: "Use when \\"vague\\""'
        )
        meta = vp.parse_frontmatter(text)
        self.assertIs(meta["disable-model-invocation"], True)
        self.assertEqual(meta["description"], 'Use when "vague"')

    def assert_rejected(self, text: str) -> None:
        with self.assertRaises(vp.FrontmatterError):
            vp.parse_frontmatter(text)

    def test_rejects_bom(self) -> None:
        self.assert_rejected("\ufeff" + frontmatter('name: just-ask\ndescription: "Use when x"'))

    def test_rejects_crlf(self) -> None:
        self.assert_rejected(
            frontmatter('name: just-ask\ndescription: "Use when x"').replace("\n", "\r\n")
        )

    def test_rejects_multiline_scalar(self) -> None:
        self.assert_rejected(frontmatter("name: just-ask\ndescription: |\n  folded"))

    def test_rejects_empty_value(self) -> None:
        self.assert_rejected(frontmatter('name:\ndescription: "Use when x"'))

    def test_rejects_unquoted_description_with_colon(self) -> None:
        self.assert_rejected(frontmatter("name: just-ask\ndescription: Use when a: b"))

    def test_rejects_unescaped_inner_quotes(self) -> None:
        self.assert_rejected(frontmatter('name: just-ask\ndescription: "Use when "x" happens"'))

    def test_rejects_trailing_comment_hazard(self) -> None:
        self.assert_rejected(frontmatter('name: just-ask\ndescription: "Use when x" # note'))

    def test_rejects_duplicate_keys(self) -> None:
        self.assert_rejected(
            frontmatter('name: just-ask\nname: just-ask2\ndescription: "Use when x"')
        )

    def test_rejects_nested_indentation(self) -> None:
        self.assert_rejected(frontmatter('name: just-ask\n  description: "Use when x"'))

    def test_rejects_list_items(self) -> None:
        self.assert_rejected(frontmatter("name: just-ask\n- item"))

    def test_rejects_missing_delimiters(self) -> None:
        self.assert_rejected("---\nname: just-ask\n")
        self.assert_rejected("name: just-ask\n")


class SkillValidationTests(unittest.TestCase):
    """Exercise skill folder validation and agents/openai.yaml rules."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.skills = self.root / "skills"
        self.skills.mkdir()

    def test_valid_auto_skill(self) -> None:
        make_skill(self.root, "just-ask", "Use when the request is vague.", body="Body.")
        self.assertEqual(vp.validate_skills_dir(self.skills), [])

    def test_valid_manual_skill_accepts_quoted_false_and_comments(self) -> None:
        skill_dir = make_skill(
            self.root,
            "just-rewind",
            "Audit the session when explicitly asked.",
            manual=True,
            policy='"false"',
        )
        (skill_dir / "agents" / "openai.yaml").write_text(
            'interface: # heading\n  display_name: "Rewind"\n'
            '  short_description: "Audit"\npolicy:\n  allow_implicit_invocation: "false"\n',
            encoding="utf-8",
        )
        self.assertEqual(vp.validate_skills_dir(self.skills), [])

    def test_openai_yaml_rejects_nested_empty_and_duplicate_keys(self) -> None:
        skill_dir = make_skill(self.root, "just-ask", "Use when vague.")
        (skill_dir / "agents" / "openai.yaml").write_text(
            'interface:\n  display_name: "Ask"\n  nested:\n    short_description: "Bad"\n',
            encoding="utf-8",
        )
        self.assertTrue(vp.validate_skills_dir(self.skills))
        (skill_dir / "agents" / "openai.yaml").write_text(
            'interface:\n  display_name: ""\n  display_name: "Dup"\n  short_description: "Ok"\n',
            encoding="utf-8",
        )
        errors = vp.validate_skills_dir(self.skills)
        self.assertTrue(any("empty value" in e or "duplicate key" in e for e in errors))

    def test_auto_prefix_and_description_budgets(self) -> None:
        make_skill(self.root, "just-ask", "Handles vague requests.")
        self.assertTrue(
            any("Auto description must start" in e for e in vp.validate_skills_dir(self.skills))
        )

    def test_description_over_250_bytes_and_auto_sum(self) -> None:
        make_skill(self.root, "just-ask", "Use when " + "x" * 242)
        self.assertTrue(any("exceeds 250 B" in e for e in vp.validate_skills_dir(self.skills)))
        for index in range(6):
            make_skill(self.root, f"just-auto-{index}", "Use when " + "x" * 241)
        self.assertTrue(
            any("Auto descriptor sum" in e for e in vp.validate_skills_dir(self.skills))
        )

    def test_manual_rules_and_policy_flags(self) -> None:
        make_skill(self.root, "just-handoff", "Use when work moves.", manual=True, policy="false")
        self.assertTrue(any("Manual description" in e for e in vp.validate_skills_dir(self.skills)))
        make_skill(
            self.root, "just-setup", "Configure repo.", manual=True, guard=False, policy="false"
        )
        self.assertTrue(any("portability guard" in e for e in vp.validate_skills_dir(self.skills)))
        make_skill(self.root, "just-rewind", "Audit session.", manual=True)
        self.assertTrue(
            any("must be false for Manual" in e for e in vp.validate_skills_dir(self.skills))
        )
        make_skill(self.root, "just-ask", "Use when vague.", policy="false")
        self.assertTrue(
            any("must be absent for Auto" in e for e in vp.validate_skills_dir(self.skills))
        )

    def test_layout_name_and_missing_adapter(self) -> None:
        skill_dir = make_skill(
            self.root, "just-ask", "Use when vague.", body="See references/ok.md."
        )
        (skill_dir / "scripts").mkdir()
        (skill_dir / "references").mkdir()
        (skill_dir / "references" / "ok.md").write_text("# Ok\n", encoding="utf-8")
        (skill_dir / "references" / "orphan.md").write_text("# Orphan\n", encoding="utf-8")
        errors = vp.validate_skills_dir(self.skills)
        self.assertTrue(any("scripts/ folders" in e for e in errors))
        self.assertTrue(any("orphan reference" in e for e in errors))
        (skill_dir / "agents" / "openai.yaml").unlink()
        self.assertTrue(
            any("missing agents/openai.yaml" in e for e in vp.validate_skills_dir(self.skills))
        )
        other = self.skills / "just-other"
        other.mkdir()
        (other / "SKILL.md").write_text(
            frontmatter('name: wrong\ndescription: "Use when x"'), encoding="utf-8"
        )
        write_openai(other)
        self.assertTrue(any("must equal folder" in e for e in vp.validate_skills_dir(self.skills)))


class RepoHygieneTests(unittest.TestCase):
    """Exercise secret scanning, Markdown links, router, .just/, and CRLF checks."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True, capture_output=True)

    def write(self, relative: str, text: str) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def test_detects_paths_and_tokens(self) -> None:
        samples = [
            "/" + "Users/" + "alice" + "/repo\n",
            "/" + "home/" + "alice" + "/repo\n",
            "C:" + "\\" + "Users" + "\\" + "bob" + "\\repo\n",
            "C:/" + "Users/" + "bob" + "/repo\n",
            "AKIA" + "ABCDEFGHIJKLMNOP" + "\n",
            "-----BEGIN " + "RSA " + "PRIVATE KEY-----\n",
            "ghp_" + "a" * 36 + "\n",
            "github_pat_" + "a" * 22 + "\n",
            "sk-" + "b" * 20 + "\n",
            "sk-ant-api03-" + "c" * 20 + "\n",
            "sk-proj-" + "d" * 20 + "\n",
            "xoxb-" + "1234567890-abcdef\n",
        ]
        for index, sample in enumerate(samples):
            self.write(f"tests/case_{index}.md", sample)
            self.assertTrue(vp.scan_secrets_and_paths(self.root), f"sample {index}")
            (self.root / f"tests/case_{index}.md").unlink()

    def test_placeholders_and_relative_users_folder_do_not_trigger(self) -> None:
        self.write(
            "notes.md",
            "<home-dir> task-abcdefghijklmnopqrstuv src/" + "Users" + "/models/foo.py\n",
        )
        self.assertEqual(vp.scan_secrets_and_paths(self.root), [])

    def test_markdown_links_edges(self) -> None:
        self.write("a b.md", "# Space\n")
        self.write("file(1).md", "# Parens\n")
        self.write("b.md", "# B\n")
        self.write(
            "doc.md",
            "[ok](a%20b.md) [p](file(1).md) [tel](tel:+123)\n"
            "`[ignored](missing.md)`\n```\n[also](missing2.md)\n```\n",
        )
        self.assertEqual(vp.check_markdown_links(self.root), [])
        for bad in ("B.md", "../../outside.md", "/abs.md", "missing.md"):
            self.write("bad.md", f"[x]({bad})\n")
            self.assertTrue(vp.check_markdown_links(self.root), bad)
            (self.root / "bad.md").unlink()

    def test_router_and_gitattributes_negative_cases(self) -> None:
        self.assertTrue(vp.validate_router(self.root))
        self.write("rules/AGENTS.md", "line1\rline2\n")
        self.assertTrue(vp.validate_router(self.root))
        self.write("rules/AGENTS.md", "hello\x1bworld\n")
        self.assertTrue(vp.validate_router(self.root))
        self.write("rules/AGENTS.md", "\n".join(["x"] * 41) + "\n")
        self.assertTrue(vp.validate_router(self.root))
        self.write("rules/AGENTS.md", "a" * 1201 + "\n")
        self.assertTrue(vp.validate_router(self.root))
        (self.root / "rules" / "AGENTS.md").write_bytes(b"\xff\xfe")
        self.assertTrue(vp.validate_router(self.root))
        self.write(".gitattributes", "# * text=auto eol=lf\n")
        self.assertTrue(vp.validate_gitattributes(self.root))

    def test_tracked_just_and_crlf_rejected(self) -> None:
        self.write(".just/note.md", "private\n")
        subprocess.run(["git", "add", "-f", ".just/note.md"], cwd=self.root, check=True)
        self.assertTrue(vp.check_no_tracked_just(self.root))
        self.write("win.txt", "a\r\nb\n")
        self.assertTrue(vp.check_no_crlf(self.root))


class LiveRepositoryTests(unittest.TestCase):
    """Assert the Wave 0 repository satisfies every package invariant."""

    def test_router_is_small_and_lf_only(self) -> None:
        path = REPO_ROOT / "rules" / "AGENTS.md"
        data = path.read_bytes()
        self.assertNotIn(b"\r", data)
        self.assertLessEqual(len(data.decode("utf-8").splitlines()), 40)
        self.assertLessEqual(len(data), 1200)
        self.assertEqual(vp.validate_router(REPO_ROOT), [])

    def test_full_package_validation_passes(self) -> None:
        self.assertEqual(vp.validate_repository(REPO_ROOT), [])


if __name__ == "__main__":
    unittest.main()
