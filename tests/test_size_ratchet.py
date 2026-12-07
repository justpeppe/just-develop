"""Run the file-size ratchet script and shim embedded in the setup reference."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REFERENCE = REPO_ROOT / "skills" / "just-setup" / "references" / "size-ratchet.md"
CAP = 20_000


def _block(language: str) -> str:
    text = REFERENCE.read_text(encoding="utf-8")
    blocks = re.findall(rf"^```{language}\n(.*?)^```$", text, re.MULTILINE | re.DOTALL)
    if len(blocks) != 1:
        raise AssertionError(f"expected one {language} block, found {len(blocks)}")
    return blocks[0]


class SizeRatchetTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.repo = base / "repo"
        self.repo.mkdir()
        self.script = base / "file-size-ratchet.py"
        self.script.write_text(_block("python"), encoding="utf-8", newline="\n")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "tester")
        self.git("config", "user.email", "tester@example.invalid")

    def git(self, *args: str, cwd: Path | None = None, check: bool = True):
        return subprocess.run(
            ["git", *args],
            cwd=cwd or self.repo,
            env=self.env,
            capture_output=True,
            check=check,
            timeout=60,
        )

    def write(self, name: str, size: int, fill: bytes = b"a") -> None:
        (self.repo / name).write_bytes(fill * size)
        self.git("add", "--", name)

    def commit(self) -> None:
        self.git("commit", "-q", "-m", "step")

    def stage_entry(self, mode: str, name: str, content: bytes) -> None:
        """Stage a blob under any mode and name without touching the filesystem."""
        blob = subprocess.run(
            ["git", "hash-object", "-w", "--stdin"],
            cwd=self.repo,
            env=self.env,
            input=content,
            capture_output=True,
            check=True,
            timeout=60,
        ).stdout.decode()
        self.git("update-index", "--add", "--cacheinfo", f"{mode},{blob.strip()},{name}")

    def run_ratchet(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-X", "utf8", "-I", str(self.script), *args],
            cwd=self.repo,
            env=self.env,
            capture_output=True,
            check=False,
            timeout=60,
        )

    def assert_exit(self, code: int, *args: str) -> None:
        result = self.run_ratchet(*args)
        self.assertEqual(result.returncode, code, result.stderr)

    def test_new_file_on_unborn_head(self) -> None:
        self.write("exact.txt", CAP)
        self.assert_exit(0)
        self.write("big.txt", CAP + 1)
        self.assert_exit(1)

    def test_crossing_the_cap(self) -> None:
        self.write("grow.txt", CAP - 10)
        self.commit()
        self.write("grow.txt", CAP + 1)
        self.assert_exit(1)

    def test_legacy_allowance_boundary(self) -> None:
        self.write("legacy.txt", 30_000)
        self.commit()
        self.write("legacy.txt", 31_000)
        self.assert_exit(0)
        self.write("legacy.txt", 31_001)
        self.assert_exit(1)
        self.write("legacy.txt", 25_000)
        self.assert_exit(0)

    def test_pure_rename_with_unicode_path(self) -> None:
        self.write("vecchio-è.txt", 30_000)
        self.commit()
        self.git("mv", "vecchio-è.txt", "nuovo-ü 文.txt")
        self.assert_exit(0)

    def test_new_oversized_unicode_path_fails(self) -> None:
        self.write("città 文.txt", CAP + 1)
        self.assert_exit(1)

    def test_copy_of_oversized_file_fails(self) -> None:
        self.write("legacy.txt", 30_000)
        self.commit()
        self.write("copy.txt", 30_000)
        self.write("legacy.txt", 30_001)
        for renames in ("true", "copies"):
            self.git("config", "diff.renames", renames)
            result = self.run_ratchet()
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn(b"copy.txt", result.stderr)
            self.assertNotIn(b"legacy.txt", result.stderr)

    def test_copy_status_gets_no_legacy_allowance(self) -> None:
        namespace = {"__name__": "ratchet"}
        exec(compile(_block("python"), "ratchet", "exec"), namespace)
        namespace["git"] = lambda *args: b"C100\0a\0b\0R100\0c\0d\0M\0e\0"
        self.assertEqual(namespace["changed"]([]), [(None, "b"), ("c", "d"), ("e", "e")])

    def test_staged_symlink_does_not_crash(self) -> None:
        self.stage_entry("120000", "link", b"missing-target")
        self.assert_exit(0)
        self.commit()
        self.stage_entry("100644", "link", b"a" * (CAP + 1))
        self.assert_exit(1)

    def test_oversized_path_with_spaces_and_quotes_fails(self) -> None:
        quote = "" if os.name == "nt" else '"'
        name = f"dir name/it's {quote}très{quote} 文.txt"
        self.stage_entry("100644", name, b"a" * (CAP + 1))
        result = self.run_ratchet()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(name.encode(), result.stderr)

    def test_lockfiles_binary_and_minified_are_skipped(self) -> None:
        for name in ("package-lock.json", "yarn.lock", "go.sum", "app.min.js"):
            self.write(name, CAP + 1)
        self.write("blob.bin", CAP + 1, b"\x00")
        self.assert_exit(0)

    def test_base_mode_for_ci(self) -> None:
        self.write("seed.txt", 10)
        self.commit()
        self.git("switch", "-q", "-c", "topic")
        self.write("big.txt", CAP + 1)
        self.commit()
        self.assert_exit(1, "--base", "main")
        self.assert_exit(0, "--base", "topic")
        self.assert_exit(2, "--base", "missing-ref")
        self.assert_exit(2, "--unknown")

    @unittest.skipIf(os.name == "nt", "shim run needs a POSIX shell")
    def test_shim_blocks_commit_in_main_and_linked_worktree(self) -> None:
        git_dir = self.repo / ".git"
        (git_dir / "file-size-ratchet.py").write_bytes(self.script.read_bytes())
        hook = git_dir / "hooks" / "pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\n" + _block("sh") + "exit 0\n", encoding="utf-8")
        hook.chmod(0o755)
        self.write("ok.txt", 10)
        self.commit()
        linked = self.repo.parent / "linked"
        self.git("worktree", "add", "-q", str(linked))
        for tree in (self.repo, linked):
            (tree / "big.txt").write_bytes(b"a" * (CAP + 1))
            self.git("add", "big.txt", cwd=tree)
            result = self.git("commit", "-q", "-m", "big", cwd=tree, check=False)
            self.assertNotEqual(result.returncode, 0, tree.name)
            self.assertIn(b"big.txt", result.stderr)


if __name__ == "__main__":
    unittest.main()
