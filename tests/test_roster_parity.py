"""C3 roster-parity, unknown just-* reference, and cross-skill invariant tests."""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

import package_tools  # noqa: E402
import repo_checks  # noqa: E402

AUTO_SKILLS = (
    "just-ask",
    "just-research",
    "just-aim-higher",
    "just-prototype",
    "just-develop",
    "just-code-design",
    "just-tdd",
    "just-debug",
    "just-code-review",
    "just-ux-and-ui",
)
MANUAL_SKILLS = ("just-rewind", "just-setup", "just-handoff")
ALL_SKILLS = AUTO_SKILLS + MANUAL_SKILLS
SEQUENTIAL_SKILLS = (
    "just-aim-higher",
    "just-debug",
    "just-develop",
    "just-handoff",
    "just-research",
    "just-rewind",
    "just-setup",
)
MULTI_MODE_SKILLS = ("just-ask", "just-code-review", "just-prototype")
CHECKLIST_SKILLS = ("just-code-design", "just-tdd", "just-ux-and-ui")
ALLOWED_JUST_NAMES = frozenset(ALL_SKILLS + ("just-develop",))
SKIP_JUST_SCAN = frozenset({"tests/test_package_validator.py", "tests/test_roster_parity.py"})
FRESH_CONTEXT_SKILLS = (
    "just-ask",
    "just-research",
    "just-develop",
    "just-tdd",
    "just-code-review",
)
FRESH_CONTEXT_LINE = (
    "Start every subagent with a fresh context window; "
    "pass only an isolated task block and exact file paths."
)
JUST_TOKEN_PATTERN = re.compile(r"\bjust-[a-z0-9-]+\b")
ROSTER_ROW_PATTERN = re.compile(r"^\| `/?(just-[a-z-]+)` \|", re.MULTILINE)
STEP_HEADING_PATTERN = re.compile(r"^Step (\d+) — .+")
MODE_HEADING_PATTERN = re.compile(r"^Mode (\d+) — .+")
LEGACY_HEADING_PATTERN = re.compile(r"^(?:Phase |Step \d+:|(?:\d+)\.)")


def _markdown_headings(text: str) -> list[tuple[int, str]]:
    """Return ``(level, title)`` for H1/H2 headings outside frontmatter and code fences."""
    lines = text.splitlines()
    start = 0
    if lines and lines[0] == "---":
        try:
            start = lines.index("---", 1) + 1
        except ValueError:
            start = 0
    headings: list[tuple[int, str]] = []
    in_fence = False
    for line in lines[start:]:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("# "):
            headings.append((1, line[2:].strip()))
        elif line.startswith("## "):
            headings.append((2, line[3:].strip()))
    return headings


def _just_scan_scope(root: Path) -> list[tuple[str, Path]]:
    """Return tracked/untracked Markdown, Python, NOTICE, and LICENSE files outside skips."""
    resolved_root = root.resolve()
    scoped: list[tuple[str, Path]] = []
    for path in repo_checks.repo_files(root):
        try:
            relative = path.resolve().relative_to(resolved_root).as_posix()
        except (OSError, ValueError):
            continue
        if relative in SKIP_JUST_SCAN:
            continue
        if path.suffix.lower() in (".md", ".py") or path.name in ("NOTICE", "LICENSE"):
            scoped.append((relative, path))
    return sorted(scoped)


def scan_unknown_just_refs(root: Path) -> list[str]:
    """Flag any just-* token outside the official 13-skill + plugin allowlist."""
    errors: list[str] = []
    for relative, path in _just_scan_scope(root):
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in JUST_TOKEN_PATTERN.finditer(text):
            token = match.group(0)
            if token not in ALLOWED_JUST_NAMES:
                errors.append(f"{relative}: unknown reference {token!r}")
    return errors


class RosterParityTests(unittest.TestCase):
    """Verify Wave 2 skill roster, parity across docs, and cross-skill invariants."""

    def test_exact_thirteen_skills_and_invocation_modes(self) -> None:
        skills_dir = REPO_ROOT / "skills"
        found = {p.name for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith(".")}
        self.assertEqual(found, set(ALL_SKILLS))
        self.assertEqual([p.name for p in skills_dir.iterdir() if p.is_file()], [])
        for name in ALL_SKILLS:
            meta = package_tools.parse_frontmatter(
                (skills_dir / name / "SKILL.md").read_text(encoding="utf-8")
            )
            if name in MANUAL_SKILLS:
                self.assertIs(meta.get("disable-model-invocation"), True, name)
            else:
                self.assertNotIn("disable-model-invocation", meta, name)

    def test_roster_parity_across_docs_and_adapters(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        router = (REPO_ROOT / "rules" / "AGENTS.md").read_text(encoding="utf-8")
        portability = (REPO_ROOT / "docs" / "portability.md").read_text(encoding="utf-8")
        readme_rows = ROSTER_ROW_PATTERN.findall(readme)
        portability_rows = ROSTER_ROW_PATTERN.findall(portability)
        self.assertEqual(len(readme_rows), len(ALL_SKILLS))
        self.assertEqual(set(readme_rows), set(ALL_SKILLS))
        self.assertEqual(len(portability_rows), len(ALL_SKILLS))
        self.assertEqual(set(portability_rows), set(ALL_SKILLS))
        for name in ALL_SKILLS:
            self.assertIn(name, router, f"{name} missing from rules/AGENTS.md")
            self.assertTrue(
                (REPO_ROOT / "skills" / name / "agents" / "openai.yaml").is_file(), name
            )

    def test_unknown_just_references_scanner(self) -> None:
        self.assertEqual(scan_unknown_just_refs(REPO_ROOT), [])
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for bad in ("just-ship", "just-retro"):
                (root / "README.md").write_text(f"Try /{bad} now.\n", encoding="utf-8")
                (root / "helper.py").write_text(f"SKILL = '{bad}'\n", encoding="utf-8")
                errors = scan_unknown_just_refs(root)
                self.assertTrue(any("README.md" in e and bad in e for e in errors), bad)
                self.assertTrue(any("helper.py" in e and bad in e for e in errors), bad)

    def test_fresh_context_invariant_verbatim(self) -> None:
        for name in FRESH_CONTEXT_SKILLS:
            text = (REPO_ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(FRESH_CONTEXT_LINE, text, name)

    def test_single_owner_references(self) -> None:
        owners: dict[str, list[str]] = {}
        for ref in sorted((REPO_ROOT / "skills").glob("*/references/*.md")):
            owners.setdefault(ref.name, []).append(ref.parent.parent.name)
        duplicates = {name: locs for name, locs in owners.items() if len(locs) > 1}
        self.assertEqual(duplicates, {})

    def test_full_repository_validation_with_skills_and_manifests(self) -> None:
        self.assertEqual(
            package_tools.validate_repository(
                REPO_ROOT, require_skills=True, require_manifests=True
            ),
            [],
        )

    def test_skill_heading_anatomy(self) -> None:
        partition = list(SEQUENTIAL_SKILLS + MULTI_MODE_SKILLS + CHECKLIST_SKILLS)
        self.assertEqual(len(partition), len(ALL_SKILLS))
        self.assertEqual(set(partition), set(ALL_SKILLS))
        for name in ALL_SKILLS:
            text = (REPO_ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            headings = _markdown_headings(text)
            h1s = [title for level, title in headings if level == 1]
            h2s = [title for level, title in headings if level == 2]
            self.assertTrue(h1s and h1s[0] == name, f"{name}: first H1 must be {name!r}")
            self.assertTrue(h2s and h2s[-1] == "Done when", f"{name}: last H2 must be Done when")
            for title in h2s:
                self.assertIsNone(
                    LEGACY_HEADING_PATTERN.match(title),
                    f"{name}: legacy H2 heading {title!r}",
                )
            if name in SEQUENTIAL_SKILLS:
                nums = [
                    int(m.group(1))
                    for title in h2s
                    if (m := STEP_HEADING_PATTERN.match(title)) is not None
                ]
                self.assertGreaterEqual(len(nums), 2, name)
                self.assertIn(nums[0], (0, 1), name)
                self.assertEqual(nums, list(range(nums[0], nums[0] + len(nums))), name)
            elif name in MULTI_MODE_SKILLS:
                nums = [
                    int(m.group(1))
                    for title in h2s
                    if (m := MODE_HEADING_PATTERN.match(title)) is not None
                ]
                self.assertGreaterEqual(len(nums), 2, name)
                self.assertEqual(nums, list(range(1, len(nums) + 1)), name)
            elif name in CHECKLIST_SKILLS:
                for title in h2s:
                    self.assertFalse(
                        title.startswith(("Step ", "Mode ")),
                        f"{name}: checklist skill should use thematic H2 headings, got {title!r}",
                    )

    def test_external_guidance_consent_and_no_hardcoded_npx(self) -> None:
        for skill in ("just-ux-and-ui", "just-prototype"):
            text = (REPO_ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            normalized = " ".join(text.split())
            self.assertIn("DISABLE_TELEMETRY=1", normalized, skill)
            self.assertIn("Not checked: modern-web-guidance not used", normalized, skill)
            self.assertIn("ask once in plain language before calling it", normalized, skill)
            self.assertNotIn("npx -y modern-web-guidance", normalized, skill)
            self.assertNotIn("pnpx modern-web-guidance", normalized, skill)

    def test_plan_folder_and_user_chosen_archive(self) -> None:
        develop = (REPO_ROOT / "skills" / "just-develop" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`.just/plans/<slug>/plan.md`", develop)
        self.assertIn("if an older `.just/<slug>/plan.md` exists, keep using that folder", develop)
        for needle in (
            "**First run in this project:**",
            "`/just-setup` is a read-only check",
            "Never run it yourself and never wait for this answer",
            "so it is offered only once",
        ):
            self.assertIn(needle, develop)
        finish_path = REPO_ROOT / "skills" / "just-develop" / "references" / "finish-branch.md"
        finish = " ".join(finish_path.read_text(encoding="utf-8").split())
        for needle in (
            "In the Step 3 message, list only the items that exist and ask which to archive",
            "archive only what the user picks",
            'silence or "none" moves nothing',
            "Never offer `.just/decisions/`.",
        ):
            self.assertIn(needle, finish)

    def test_prototype_isolation_invariants(self) -> None:
        proto = (REPO_ROOT / "skills" / "just-prototype" / "SKILL.md").read_text(encoding="utf-8")
        finish_path = REPO_ROOT / "skills" / "just-develop" / "references" / "finish-branch.md"
        finish = finish_path.read_text(encoding="utf-8")
        self.assertIn(".just/prototype/<slug>/", proto)
        self.assertIn("prototype/<slug>", proto)
        for skipped in ("just-tdd", "just-ux-and-ui", "just-code-design"):
            self.assertIn(skipped, proto)
        self.assertNotIn("mattpocock", proto.lower())
        self.assertNotIn("matt pocock", proto.lower())
        self.assertIn("prototype/<slug>", finish)
        self.assertIn("Never offer `git merge`", finish)

    def test_local_prototype_git_exclude_sandbox(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            exclude_rel = subprocess.run(
                ["git", "rev-parse", "--git-path", "info/exclude"],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            exclude_path = root / exclude_rel
            exclude_path.parent.mkdir(parents=True, exist_ok=True)
            exclude_path.write_text(".just/\n", encoding="utf-8")
            sandbox = root / ".just" / "prototype" / "demo" / "index.html"
            sandbox.parent.mkdir(parents=True, exist_ok=True)
            sandbox.write_text("<h1>Prototype</h1>\n", encoding="utf-8")
            status = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            self.assertEqual(status, "")
            self.assertFalse((root / ".gitignore").exists())

    def test_compute_with_scripts_invariants(self) -> None:
        compute_ref = (
            REPO_ROOT / "skills" / "just-develop" / "references" / "compute-with-scripts.md"
        )
        self.assertTrue(compute_ref.is_file(), "missing compute-with-scripts.md")
        ref_txt = compute_ref.read_text(encoding="utf-8")
        for needle in (
            ".venv",
            "uv run --no-sync",
            "-I",
            "node",
            "Decimal",
            "never import the reviewed code",
            "Not checked: not computed",
        ):
            self.assertIn(needle, ref_txt)

        dev_txt = (REPO_ROOT / "skills" / "just-develop" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/compute-with-scripts.md", dev_txt)
        self.assertIn("Not checked: not computed", dev_txt)

        for sibling in ("just-debug", "just-tdd", "just-aim-higher"):
            stxt = (REPO_ROOT / "skills" / sibling / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("Not checked: not computed", stxt, sibling)
            self.assertNotIn("compute-with-scripts.md", stxt, sibling)

        rev_txt = (
            REPO_ROOT / "skills" / "just-code-review" / "references" / "code-review.md"
        ).read_text(encoding="utf-8")
        self.assertIn("without importing the reviewed code", rev_txt)
        self.assertIn("not computed", rev_txt)

    def test_code_design_and_review_calibration_invariants(self) -> None:
        design_path = REPO_ROOT / "skills" / "just-code-design" / "SKILL.md"
        design_bytes = design_path.read_bytes()
        self.assertLessEqual(len(design_bytes), 4000)
        design_txt = design_bytes.decode("utf-8")
        for needle in (
            "No symptom patches",
            "20,000 B",
            "TODO:",
            "Simplification Gate",
            "just-aim-higher",
            "references/conventions-gate.md",
            "Make Illegal States Unrepresentable",
            "Parse, Don't Validate",
            "Pure Core / Imperative Shell",
            "Chesterton's Fence",
            "Deep Modules",
            "Measure Before Optimizing",
            "Safety Floor",
        ):
            self.assertIn(needle, design_txt)

        rev_txt = (
            REPO_ROOT / "skills" / "just-code-review" / "references" / "code-review.md"
        ).read_text(encoding="utf-8")
        for needle in (
            "Report when:",
            "Drop when:",
            "Never drop correctness, security, data-loss, or Safety Floor findings",
            "pass-through wrappers",
        ):
            self.assertIn(needle, rev_txt)

        setup_txt = (REPO_ROOT / "skills" / "just-setup" / "SKILL.md").read_text(encoding="utf-8")
        for needle in (
            "Run ONLY when explicitly requested by the user; do not auto-invoke.",
            "the only hook this skill writes is the one the user confirms in Action 3",
            "on this PC",
            "### Action 4 — personal `coding-standards` skill (optional)",
            "Never preselected; offer it once",
            "Never overwrite an existing file",
            "Repo rules win: if AGENTS.md or CLAUDE.md says otherwise, follow the repo.",
            "`~/.claude/skills/coding-standards/SKILL.md`",
        ):
            self.assertIn(needle, setup_txt)

    def test_delegation_roles_and_verifier_invariants(self) -> None:
        def norm(path: str) -> str:
            return " ".join((REPO_ROOT / path).read_text(encoding="utf-8").split())

        deleg = norm("skills/just-develop/references/delegation.md")
        for needle in (
            "| Fast |",
            "| Execution |",
            "| Strong |",
            "not a reason to do a task inline",
            "different model",
            "rerun one tier up once",
            "a Strong worker has no tier above",
            "one tier above the author (Execution author -> Strong reviewer)",
            "No nested subagents: workers never spawn their own.",
            "the work itself still goes to a worker",
            "unverified",
            "## Fallback ladder",
            "Never claim a worker or isolation that did not exist.",
        ):
            self.assertIn(needle, deleg)
        dev = norm("skills/just-develop/SKILL.md")
        self.assertIn("not a reason to do a task inline", dev)
        self.assertIn("by role", dev)
        self.assertNotIn("Inline only for Track 2", deleg)
        rows = dict(re.findall(r"\| (Fast|Execution|Strong) \| ([^|]+) \|", deleg))
        self.assertIn("reviewing Execution work", rows["Strong"])
        self.assertNotIn("review", rows["Execution"])
        mapping = re.search(r"haiku = Fast, sonnet = Execution, opus = Strong", deleg)
        self.assertIsNotNone(mapping)
        glossary = norm("skills/just-develop/references/glossary.md")
        self.assertNotIn("suite plus self-check", glossary)
        self.assertIn("reviewing Execution work", glossary)
        review = norm("skills/just-code-review/SKILL.md")
        self.assertIn("different from the one that wrote the diff", review)
        self.assertIn("Not checked: same-model verifier", review)


if __name__ == "__main__":
    unittest.main()
