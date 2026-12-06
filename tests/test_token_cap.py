"""Tests for the per-file byte budget helper in tests/token_cap_tools.py."""

from __future__ import annotations

import contextlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

import token_cap_tools as tc  # noqa: E402


class TokenCapTests(unittest.TestCase):
    """Exercise explicit paths, Git blobs, worktree edits, and CWD handling."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True, capture_output=True)
        (self.root / ".gitignore").write_text("ignored.bin\n", encoding="utf-8")

    def write(self, name: str, size: int) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"a" * size)
        return path

    def test_exact_limit_passes(self) -> None:
        self.write("exact.txt", 20000)
        self.assertEqual(tc.token_cap_errors(self.root, ["exact.txt"]), [])

    def test_over_limit_fails(self) -> None:
        self.write("over.txt", 20001)
        errors = tc.token_cap_errors(self.root, ["over.txt"])
        self.assertTrue(any("20001 B" in error for error in errors))

    def test_lockfile_is_exempt(self) -> None:
        self.write("package-lock.json", 20001)
        self.assertEqual(tc.token_cap_errors(self.root, ["package-lock.json"]), [])

    def test_image_is_exempt(self) -> None:
        self.write("logo.png", 30000)
        self.assertEqual(tc.token_cap_errors(self.root, ["logo.png"]), [])

    def test_nul_binary_is_exempt(self) -> None:
        path = self.root / "blob.bin"
        path.write_bytes(b"\x00" + b"a" * 20000)
        self.assertEqual(tc.token_cap_errors(self.root, ["blob.bin"]), [])

    def test_staged_blob_is_checked(self) -> None:
        self.write("staged.txt", 20001)
        subprocess.run(["git", "add", "staged.txt"], cwd=self.root, check=True)
        errors = tc.token_cap_errors(self.root)
        self.assertTrue(any("staged.txt" in error for error in errors))

    def test_modified_tracked_file_is_checked(self) -> None:
        path = self.write("tracked.txt", 10)
        subprocess.run(["git", "add", "tracked.txt"], cwd=self.root, check=True)
        path.write_bytes(b"a" * 20001)
        errors = tc.token_cap_errors(self.root)
        self.assertTrue(any("tracked.txt" in error for error in errors))

    def test_deleted_tracked_file_is_handled(self) -> None:
        path = self.write("deleted.txt", 10)
        subprocess.run(["git", "add", "deleted.txt"], cwd=self.root, check=True)
        path.unlink()
        self.assertEqual(tc.token_cap_errors(self.root), [])

    def test_untracked_file_is_checked(self) -> None:
        self.write("untracked.txt", 20001)
        errors = tc.token_cap_errors(self.root)
        self.assertTrue(any("untracked.txt" in error for error in errors))

    def test_spaces_and_unicode_filename_is_checked(self) -> None:
        self.write("spazio café.txt", 20001)
        errors = tc.token_cap_errors(self.root)
        self.assertTrue(any("spazio caf" in error for error in errors))

    def test_nested_git_directory_is_skipped_cleanly(self) -> None:
        nested = self.root / "nested"
        nested.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=nested, check=True, capture_output=True)
        (nested / "small.txt").write_text("ok\n", encoding="utf-8")
        self.assertEqual(tc.token_cap_errors(self.root), [])

    def test_ignored_file_is_skipped(self) -> None:
        self.write("ignored.bin", 30000)
        self.assertEqual(tc.token_cap_errors(self.root), [])

    def test_relative_root_from_external_cwd(self) -> None:
        self.write("small.txt", 10)
        with contextlib.chdir(self.root):
            self.assertEqual(tc.token_cap_errors("."), [])

    def test_live_repository_passes(self) -> None:
        self.assertEqual(tc.token_cap_errors(REPO_ROOT), [])


if __name__ == "__main__":
    unittest.main()
