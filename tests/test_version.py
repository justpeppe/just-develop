"""Tests for scripts/sync_version.py, run from external Git repositories."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "sync_version.py"
IDENTITY = ("-c", "user.name=Test", "-c", "user.email=test@example.com")


def run(*args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    """Invoke the version tool as an isolated subprocess."""
    return subprocess.run(
        [sys.executable, "-X", "utf8", "-I", str(SCRIPT), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def write_json(path: Path, payload: object) -> None:
    """Write JSON with the canonical formatting the tool emits."""
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def git(cwd: Path, *args: str) -> None:
    """Run a git command, failing the test on error."""
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


class VersionToolTests(unittest.TestCase):
    """Exercise sync, check, rollback, pointer rules, and tag verification."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        git(self.root, "init", "-q")
        self.config: dict[str, object] = {
            "version": "1.0.0",
            "targets": [
                {"file": "package.json", "pointer": "/version"},
                {"file": "app.json", "pointer": "/metadata/version"},
                {"file": "plugins.json", "pointer": "/plugins/0/version"},
            ],
        }
        self.write_fixtures()

    def write_fixtures(self) -> None:
        write_json(self.root / ".version-bump.json", self.config)
        write_json(self.root / "package.json", {"name": "demo", "version": "1.0.0"})
        write_json(self.root / "app.json", {"metadata": {"version": "1.0.0"}})
        write_json(
            self.root / "plugins.json",
            {"plugins": [{"name": "demo", "version": "1.0.0"}]},
        )

    def commit(self, message: str = "fixtures") -> None:
        subprocess.run(
            ["git", *IDENTITY, "add", "-A"],
            cwd=self.root,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", *IDENTITY, "commit", "-q", "-m", message],
            cwd=self.root,
            check=True,
            capture_output=True,
        )

    def test_sync_updates_every_pointer(self) -> None:
        result = run("--sync", "2.0.0", cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        config = json.loads((self.root / ".version-bump.json").read_text(encoding="utf-8"))
        self.assertEqual(config["version"], "2.0.0")
        package = json.loads((self.root / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(package["version"], "2.0.0")
        app = json.loads((self.root / "app.json").read_text(encoding="utf-8"))
        self.assertEqual(app["metadata"]["version"], "2.0.0")
        plugins = json.loads((self.root / "plugins.json").read_text(encoding="utf-8"))
        self.assertEqual(plugins["plugins"][0]["version"], "2.0.0")

    def test_sync_updates_multiple_pointers_in_same_file(self) -> None:
        write_json(
            self.root / "multi.json",
            {"metadata": {"version": "1.0.0"}, "plugins": [{"version": "1.0.0"}]},
        )
        self.config["targets"] = [
            {"file": "multi.json", "pointer": "/metadata/version"},
            {"file": "multi.json", "pointer": "/plugins/0/version"},
        ]
        write_json(self.root / ".version-bump.json", self.config)
        self.assertEqual(run("--sync", "2.1.0", cwd=self.root).returncode, 0)
        self.assertEqual(run("--check", cwd=self.root).returncode, 0)
        multi = json.loads((self.root / "multi.json").read_text(encoding="utf-8"))
        self.assertEqual(multi["metadata"]["version"], "2.1.0")
        self.assertEqual(multi["plugins"][0]["version"], "2.1.0")

    @unittest.skipIf(sys.platform == "win32", "POSIX permissions differ on Windows")
    def test_sync_preserves_file_mode(self) -> None:
        target = self.root / "package.json"
        target.chmod(0o644)
        self.assertEqual(run("--sync", "2.2.0", cwd=self.root).returncode, 0)
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o644)

    def test_sync_supports_pointer_escapes(self) -> None:
        write_json(self.root / "escaped.json", {"a/b": {"c~d": "1.0.0"}})
        self.config["targets"].append({"file": "escaped.json", "pointer": "/a~1b/c~0d"})
        write_json(self.root / ".version-bump.json", self.config)
        self.assertEqual(run("--sync", "1.4.0", cwd=self.root).returncode, 0)
        self.assertEqual(run("--check", cwd=self.root).returncode, 0)

    def test_rejects_invalid_rfc6901_indices(self) -> None:
        for bad_pointer in ("/plugins/+0/version", "/plugins/01/version", "/plugins/-1/version"):
            self.config["targets"] = [{"file": "plugins.json", "pointer": bad_pointer}]
            write_json(self.root / ".version-bump.json", self.config)
            result = run("--check", cwd=self.root)
            self.assertEqual(result.returncode, 1, bad_pointer)

    def test_check_passes_after_sync(self) -> None:
        self.assertEqual(run("--sync", "1.2.3", cwd=self.root).returncode, 0)
        result = run("--check", cwd=self.root)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_check_rejects_mismatch(self) -> None:
        write_json(self.root / "app.json", {"metadata": {"version": "0.9.0"}})
        result = run("--check", cwd=self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("/metadata/version", result.stderr)

    def test_sync_aborts_before_writing_when_pointer_is_missing(self) -> None:
        self.config["targets"].append({"file": "plugins.json", "pointer": "/missing/version"})
        write_json(self.root / ".version-bump.json", self.config)
        names = [".version-bump.json", "package.json", "app.json", "plugins.json"]
        before = {name: (self.root / name).read_bytes() for name in names}
        result = run("--sync", "3.0.0", cwd=self.root)
        self.assertEqual(result.returncode, 1)
        for name, data in before.items():
            self.assertEqual((self.root / name).read_bytes(), data, name)

    @unittest.skipIf(sys.platform == "win32", "directory permissions differ on Windows")
    def test_sync_restores_bytes_when_a_write_fails(self) -> None:
        locked = self.root / "locked"
        locked.mkdir()
        write_json(locked / "target.json", {"version": "1.0.0"})
        self.config["targets"].append({"file": "locked/target.json", "pointer": "/version"})
        write_json(self.root / ".version-bump.json", self.config)
        names = [
            ".version-bump.json",
            "package.json",
            "app.json",
            "plugins.json",
            "locked/target.json",
        ]
        before = {name: (self.root / name).read_bytes() for name in names}
        locked.chmod(0o500)
        self.addCleanup(locked.chmod, 0o700)
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            self.skipTest("root bypasses directory permissions")
        result = run("--sync", "4.0.0", cwd=self.root)
        self.assertEqual(result.returncode, 1)
        for name, data in before.items():
            self.assertEqual((self.root / name).read_bytes(), data, name)

    def test_annotated_tag_passes(self) -> None:
        self.commit()
        git(self.root, *IDENTITY, "tag", "-a", "v1.0.0", "-m", "release")
        self.assertEqual(run("--check", "--tag-ref", "v1.0.0", cwd=self.root).returncode, 0)
        self.assertEqual(
            run("--check", "--tag-ref", "refs/tags/v1.0.0", cwd=self.root).returncode, 0
        )

    def test_lightweight_tag_fails(self) -> None:
        self.commit()
        git(self.root, *IDENTITY, "tag", "v1.0.0")
        result = run("--check", "--tag-ref", "v1.0.0", cwd=self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not an annotated tag", result.stderr)

    def test_tag_ref_rejects_options_branches_and_revisions(self) -> None:
        self.commit()
        git(self.root, *IDENTITY, "tag", "-a", "v1.0.0", "-m", "release")
        for bad_ref in ("-p", "HEAD", "v1.0.0~0"):
            result = run("--check", f"--tag-ref={bad_ref}", cwd=self.root)
            self.assertEqual(result.returncode, 1, bad_ref)

    def test_tag_version_mismatch_fails(self) -> None:
        self.commit()
        git(self.root, *IDENTITY, "tag", "-a", "v9.9.9", "-m", "release")
        result = run("--check", "--tag-ref", "v9.9.9", cwd=self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("does not match version", result.stderr)

    def test_cli_rejects_conflicting_flags_and_missing_config(self) -> None:
        self.assertEqual(run("--sync", "2.0.0", "--check", cwd=self.root).returncode, 1)
        self.assertEqual(run("--sync", "2.0.0", "--tag-ref", "v2.0.0", cwd=self.root).returncode, 1)
        self.assertEqual(run("--check", "--config", "nope.json", cwd=self.root).returncode, 1)

    def test_rejects_target_outside_root(self) -> None:
        self.config["targets"] = [{"file": "../escape.json", "pointer": "/version"}]
        write_json(self.root / ".version-bump.json", self.config)
        self.assertEqual(run("--check", cwd=self.root).returncode, 1)

    def test_root_flag_from_external_cwd(self) -> None:
        outside = Path(self.temp.name).parent
        config = self.root / ".version-bump.json"
        result = run("--config", str(config), "--root", str(self.root), "--check", cwd=outside)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_live_repository_passes(self) -> None:
        result = run("--check", cwd=REPO_ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
