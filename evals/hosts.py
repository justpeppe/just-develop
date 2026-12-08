"""Model CLI hosts: workspace isolation, command lines, canary, and process execution."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from evals.cases import Case, build_bundle, git_env
from evals.parsers import PARSERS, Parsed

ROSTER = (
    "develop|ask|tdd|debug|code-design|code-review|prototype|aim-higher"
    "|research|ux-and-ui|setup|rewind|handoff"
)
JUST_SKILL = re.compile(r"\bjust" + r"-(?:" + ROSTER + r")\b")
CANARY_PROMPT = (
    "List exact names of all skills or plugin rules visible to you whose name starts with "
    "'just', or output NONE."
)
IGNORE = shutil.ignore_patterns(".DS_Store", "__pycache__")
DISABLED_PLUGINS = ("just-develop", "modern-web-guidance-plugin")


@dataclass(frozen=True)
class Host:
    name: str  # "claude", "agy", or "opencode"
    model: str
    timeout_s: int


DEFAULT_HOSTS = {
    "claude": Host("claude", "haiku", 180),
    "agy": Host("agy", "gemini-4-hydrogen-low", 180),
    "opencode": Host("opencode", "opencode/deepseek-v4.1-flash-free", 300),
}


def _exclude(ws: Path, *patterns: str) -> None:
    exclude = ws / ".git" / "info" / "exclude"
    if exclude.parent.is_dir():
        with exclude.open("a", encoding="utf-8") as fh:
            fh.write("\n" + "\n".join(patterns) + "\n")


def _disable_agy_plugins(ws: Path, names: tuple[str, ...]) -> None:
    for name in names:
        folder = ws / ".agents" / "plugins" / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "plugin.json").write_text(
            json.dumps({"name": name, "disabled": True}) + "\n", encoding="utf-8"
        )


def _install_agy_plugin(ws: Path, repo: Path) -> None:
    folder = ws / ".agents" / "plugins" / "just-develop"
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo / ".antigravity-plugin" / "plugin.json", folder / "plugin.json")
    shutil.copytree(repo / "rules", folder / "rules", ignore=IGNORE)
    shutil.copytree(repo / "skills", folder / "skills", ignore=IGNORE)


def prepare(host: Host, case: Case, arm: str, ws: Path, repo: Path) -> Path | None:
    """Isolate the workspace for `host`/`arm`; return the arm-B bundle file for Claude, if any."""
    if host.name == "agy":
        _disable_agy_plugins(ws, DISABLED_PLUGINS if arm == "A" else DISABLED_PLUGINS[1:])
        if arm == "B":
            _install_agy_plugin(ws, repo)
        _exclude(ws, ".agents/")
    elif host.name == "opencode":
        if case.blocks_shell:
            config = {
                "$schema": "https://opencode.ai/config.json",
                "permission": {"bash": "deny", "execute": "deny"},
            }
            (ws / "opencode.json").write_text(json.dumps(config) + "\n", encoding="utf-8")
        if arm == "B":
            (ws / "AGENTS.md").write_text(build_bundle(repo, case), encoding="utf-8")
        _exclude(ws, "opencode.json", "AGENTS.md")
    elif arm == "B" and case.kind == "ab":
        bundle = Path(tempfile.mkdtemp(prefix="evals-bundle-")) / "bundle.md"
        bundle.write_text(build_bundle(repo, case), encoding="utf-8")
        return bundle
    return None


def _claude_cmd(host: Host, case: Case, prompt: str, bundle: Path | None, repo: Path) -> list[str]:
    cmd = [
        "claude",
        "-p",
        prompt,
        "--model",
        host.model,
        "--output-format",
        "stream-json",
        "--verbose",
    ]
    cmd += ["--permission-mode", "acceptEdits", "--allowedTools", case.claude_tools]
    if case.kind == "regression":
        return cmd + ["--setting-sources", "project", "--plugin-dir", str(repo)]
    cmd.append("--safe-mode")
    return cmd + (["--append-system-prompt-file", str(bundle)] if bundle else [])


def command(host: Host, case: Case, prompt: str, bundle: Path | None, repo: Path) -> list[str]:
    if host.name == "claude":
        return _claude_cmd(host, case, prompt, bundle, repo)
    if host.name == "agy":
        wait = f"{host.timeout_s - 10}s"
        return ["agy", "-p", prompt, "--model", host.model, "--output-format", "stream-json"] + [
            "--dangerously-skip-permissions",
            "--print-timeout",
            wait,
        ]
    return ["opencode", "run", "--archived", "--auto", "--format", "json", "-m", host.model, prompt]


def execute(cmd: list[str], ws: Path, timeout_s: int) -> tuple[int, str, float]:
    """Run a model CLI; return (rc, stdout, seconds). rc=-1 means timeout."""
    start = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=ws,
            env=git_env(),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            check=False,
        )
        rc, out = proc.returncode, proc.stdout
    except subprocess.TimeoutExpired as exc:
        rc, out = -1, exc.stdout if isinstance(exc.stdout, str) else ""
    return rc, out, round(time.monotonic() - start, 1)


def parse(host: Host, stdout: str) -> Parsed:
    return PARSERS[host.name](stdout)


def canary(host: Host) -> tuple[bool, str]:
    """Arm-A isolation check: no roster skill may be visible to the host."""
    ws = Path(tempfile.mkdtemp(prefix=f"evals-canary-{host.name}-"))
    try:
        subprocess.run(["git", "init", "-q"], cwd=ws, check=True)
        if host.name == "agy":
            _disable_agy_plugins(ws, DISABLED_PLUGINS)
        if host.name == "claude":
            cmd = [
                "claude",
                "-p",
                CANARY_PROMPT,
                "--model",
                host.model,
                "--safe-mode",
                "--output-format",
                "stream-json",
            ]
            cmd.append("--verbose")
        else:
            probe = Case("canary", "ab", 1, CANARY_PROMPT, "", (), lambda _ws: None)
            cmd = command(host, probe, CANARY_PROMPT, None, ws)
        rc, out, _ = execute(cmd, ws, 120)
        reply = parse(host, out).reply.strip()
        return rc == 0 and not JUST_SKILL.search(
            reply
        ), f"{host.name} canary rc={rc}: {reply[:120]!r}"
    finally:
        shutil.rmtree(ws, ignore_errors=True)


def cli_version(host: Host) -> str:
    try:
        proc = subprocess.run(
            [host.name, "--version"], capture_output=True, text=True, timeout=30, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    return (
        (proc.stdout or proc.stderr).strip().splitlines()[0][:60]
        if (proc.stdout or proc.stderr)
        else "unknown"
    )
