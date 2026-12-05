"""Repository invariants: git hooks and always-loaded line budgets."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ALWAYS_LOADED_FILES = ("AGENTS.md", "rules/AGENTS.md")
ALWAYS_LOADED_MAX_LINES = 200


def _clean_git_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def _resolve_sh() -> str | None:
    if found := shutil.which("sh"):
        return found
    candidates = [
        Path(r"C:\Program Files\Git\bin\sh.exe"),
        Path(r"C:\Program Files (x86)\Git\bin\sh.exe"),
    ]
    if git_bin := shutil.which("git"):
        git_root = Path(git_bin).resolve().parent.parent
        candidates = [
            git_root / "bin" / "sh.exe",
            git_root / "usr" / "bin" / "sh.exe",
            *candidates,
        ]
    return next((str(c) for c in candidates if c.is_file()), None)


class TestRepoInvariants(unittest.TestCase):
    """Verify git hooks hygiene, commit-msg rules, and always-loaded budgets."""

    def test_git_hooks_executable_and_lf(self) -> None:
        sh_bin = _resolve_sh()
        self.assertIsNotNone(sh_bin, "POSIX sh binary not found")
        stage_out = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "ls-files", "--stage", "hooks/git"],
            capture_output=True,
            text=True,
            env=_clean_git_env(),
            check=True,
        ).stdout.splitlines()
        modes = {
            line.split("\t", 1)[1]: line.split(" ", 1)[0]
            for line in stage_out
            if "\t" in line
        }
        for name in ("pre-commit", "commit-msg"):
            hp = REPO_ROOT / "hooks" / "git" / name
            with self.subTest(hook=name):
                self.assertTrue(hp.is_file())
                self.assertEqual(modes.get(f"hooks/git/{name}"), "100755")
                self.assertNotIn(b"\r\n", hp.read_bytes())
                self.assertEqual(
                    subprocess.run([sh_bin, "-n", str(hp)], check=False).returncode,
                    0,
                )
                if os.name != "nt":
                    self.assertTrue(os.access(hp, os.X_OK))

    def test_commit_msg_rules(self) -> None:
        sh_bin = _resolve_sh()
        self.assertIsNotNone(sh_bin)
        hook_cm = str(REPO_ROOT / "hooks" / "git" / "commit-msg")
        good_msgs = (
            "feat(flow): add guided plan track\n",
            "fix(hooks): unify python guardrail\n\n# git comment\n",
            "docs(docs): mention Co-Authored-By policy\n",
            "merge: integrate feat/standards-alignment\n",
            "Merge branch 'dev'\n",
            "Merge branches 'a' and 'b'\n\nConflicts:\n\tAGENTS.md\n",
            "Merge pull request #4 from user/feat/x\n\nAdd x\n",
            "Merge remote-tracking branch 'origin/main'\n",
            "Merge tag 'v0.0.1'\n\nRelease\n",
            'Revert "feat(flow): x"\n',
        )
        bad_msgs = (
            "feat: missing scope\n",
            "feat(unknown): invalid scope\n",
            "feat(flow):   \n",
            "merge:   \n",
            "just plain words\n",
            "feat(flow): " + "x " * 16 + "\n",
            "feat(flow): ok\n\nbody\n",
            "merge: ok\n\nbody\n",
            "merge: " + "x " * 16 + "\n",
            "feat(flow): ok\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n",
            "Merge stuff\n",
            "Revert something\n",
        )
        with tempfile.TemporaryDirectory() as td:
            for idx, msg in enumerate(good_msgs):
                p = Path(td) / f"good_{idx}"
                p.write_text(msg, encoding="utf-8", newline="\n")
                with self.subTest(good=msg):
                    rc = subprocess.run(
                        [sh_bin, hook_cm, str(p)], capture_output=True, check=False
                    ).returncode
                    self.assertEqual(rc, 0)
            for idx, msg in enumerate(bad_msgs):
                p = Path(td) / f"bad_{idx}"
                p.write_text(msg, encoding="utf-8", newline="\n")
                with self.subTest(bad=msg):
                    rc = subprocess.run(
                        [sh_bin, hook_cm, str(p)], capture_output=True, check=False
                    ).returncode
                    self.assertNotEqual(rc, 0)

    def test_always_loaded_line_budget(self) -> None:
        total_lines = sum(
            len((REPO_ROOT / rel).read_text(encoding="utf-8").splitlines())
            for rel in ALWAYS_LOADED_FILES
        )
        self.assertLess(total_lines, ALWAYS_LOADED_MAX_LINES)

    def test_skill_references_and_links(self) -> None:
        skill_dirs = {p.parent.name for p in (REPO_ROOT / "skills").glob("*/SKILL.md")}
        non_skill_just_names = {"just-agents-config"}
        for skill_md in sorted((REPO_ROOT / "skills").glob("*/SKILL.md")):
            txt = skill_md.read_text(encoding="utf-8")
            self.assertNotIn("writing-for-agents", txt, str(skill_md))
            for ref in re.findall(r"`(just-[a-z0-9-]+)`", txt):
                if ref not in non_skill_just_names:
                    self.assertIn(ref, skill_dirs, f"{skill_md}: broken {ref}")

        top_docs = ("README.md", "SETUP.md", "AGENTS.md", "rules/AGENTS.md")
        md_files = (
            [REPO_ROOT / p for p in top_docs]
            + sorted((REPO_ROOT / "docs").glob("*.md"))
            + sorted((REPO_ROOT / "skills").glob("*/SKILL.md"))
        )
        for md in md_files:
            txt = md.read_text(encoding="utf-8")
            for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", txt):
                if target.startswith(("http://", "https://", "#", "mailto:")):
                    continue
                rel = target.split("#", 1)[0]
                if rel:
                    self.assertTrue((md.parent / rel).exists(), f"{md}: missing {rel}")

    def test_token_cap_script_and_hook_file_sizes(self) -> None:
        cap_script = REPO_ROOT / "scripts" / "check_token_cap.py"
        self.assertTrue(cap_script.is_file())
        for folder in ("hooks", "scripts", "tests"):
            for py_file in (REPO_ROOT / folder).rglob("*.py"):
                self.assertLessEqual(
                    py_file.stat().st_size,
                    20000,
                    f"{py_file} exceeds 5,000-token (20 KB) cap",
                )

        def run_cap(*args: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [sys.executable, "-X", "utf8", "-I", str(cap_script), *args],
                capture_output=True,
                text=True,
                check=False,
            )

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            small = td_path / "small.py"
            big = td_path / "big.py"
            lock = td_path / "package-lock.json"
            nul_bin = td_path / "blob.bin"
            minified = td_path / "bundle.min.js"
            small.write_bytes(b"a" * 100)
            big.write_bytes(b"a" * 20001)
            lock.write_bytes(b"a" * 30000)
            nul_bin.write_bytes(b"\x00" * 30000)
            minified.write_bytes(b"a" * 30000)

            self.assertEqual(
                run_cap(
                    "--files", str(small), str(lock), str(nul_bin), str(minified)
                ).returncode,
                0,
            )
            res_fail = run_cap("--files", str(big))
            self.assertEqual(res_fail.returncode, 1)
            self.assertIn("Split it", res_fail.stderr)
            missing_rc = run_cap("--files", str(td_path / "missing.py")).returncode
            self.assertNotEqual(missing_rc, 0)
            self.assertNotEqual(run_cap("--unknown-flag").returncode, 0)

            # Verify staged blob mode inspects index content, not unstaged edits.
            git_env = _clean_git_env()
            subprocess.run(
                ["git", "init", td], capture_output=True, env=git_env, check=True
            )
            big.write_bytes(b"a" * 20001)
            subprocess.run(
                ["git", "-C", td, "add", "big.py"],
                capture_output=True,
                env=git_env,
                check=True,
            )
            big.write_bytes(b"a" * 10)  # trimmed in working tree, still >20 KB in index
            staged_fail = subprocess.run(
                [sys.executable, "-X", "utf8", "-I", str(cap_script)],
                cwd=td,
                capture_output=True,
                text=True,
                env=git_env,
                check=False,
            )
            self.assertEqual(staged_fail.returncode, 1)


if __name__ == "__main__":
    unittest.main()
