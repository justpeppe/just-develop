"""Unified PreToolUse guardrail entrypoint for Claude, Antigravity, and Codex.

Blocks destructive or branch-mutating git operations, project secret reads
(config/env files outside safe example templates), and unbounded reads of large
JSONL transcripts (> 100 KB without a <= 100-line range).
"""

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Isolated mode (-I) omits the script directory from sys.path.
_HOOKS_DIR = str(Path(__file__).resolve().parent)
if _HOOKS_DIR not in sys.path:
    sys.path.insert(0, _HOOKS_DIR)

from guardrail_lib.git_policy import (  # noqa: E402
    REASON_GIT,
    match_dangerous_command,
)
from guardrail_lib.secret_scan import (  # noqa: E402
    REASON_SECRET,
    find_secret_in_command,
    walk_args_for_secret,
)

JSONL_MAX_BYTES = 100 * 1024
JSONL_MAX_LINES = 100
READ_TOOLS = frozenset({"read_file", "view_file", "Read"})


@dataclass(frozen=True, slots=True)
class HookRequest:
    client: str
    tool_name: str
    args: dict[str, Any]
    command: str


def parse_request(payload: Any, client_override: str | None = None) -> HookRequest:
    """Normalize a Claude Code, Antigravity, or Codex PreToolUse payload once."""
    if not isinstance(payload, dict):
        return HookRequest(client_override or "claude", "", {}, "")
    if isinstance(payload.get("toolCall"), dict):
        tc = payload["toolCall"]
        raw_args = tc.get("args")
        args = raw_args if isinstance(raw_args, dict) else {}
        tool = tc.get("name") or ""
        client = client_override or "agy"
    else:
        raw_input = payload.get("tool_input")
        args = raw_input if isinstance(raw_input, dict) else payload
        tool = payload.get("tool_name") or ""
        client = client_override or "claude"
    cmd = args.get("CommandLine") or args.get("command") or ""
    return HookRequest(
        client,
        tool if isinstance(tool, str) else "",
        args,
        cmd if isinstance(cmd, str) else "",
    )


def find_secret_in_payload(payload: Any) -> str | None:
    """Return the matched secret token anywhere in payload tool arguments, or None."""
    req = payload if isinstance(payload, HookRequest) else parse_request(payload)
    return walk_args_for_secret(req.args, "", req.tool_name)


def _parse_int(val: Any) -> int | None:
    if val is None:
        return None
    s = str(val).strip()
    try:
        return int(s) if s else None
    except ValueError:
        return None


def check_large_jsonl_read(payload: Any) -> str | None:
    """Block >100 KB .jsonl reads lacking a <=100-line StartLine/EndLine or limit."""
    req = payload if isinstance(payload, HookRequest) else parse_request(payload)
    if req.tool_name not in READ_TOOLS:
        return None
    raw_path = (
        req.args.get("Path")
        or req.args.get("AbsolutePath")
        or req.args.get("TargetFile")
        or req.args.get("file_path")
        or ""
    )
    if not isinstance(raw_path, str) or not raw_path.strip().lower().endswith(".jsonl"):
        return None
    try:
        size = Path(raw_path.strip()).stat().st_size
    except OSError:
        return None
    if size <= JSONL_MAX_BYTES:
        return None
    s_key = "StartLine" if "StartLine" in req.args else "start_line"
    e_key = "EndLine" if "EndLine" in req.args else "end_line"
    s, e = _parse_int(req.args.get(s_key)), _parse_int(req.args.get(e_key))
    if (
        s is not None
        and e is not None
        and s >= 1
        and e >= s
        and (e - s + 1) <= JSONL_MAX_LINES
    ):
        return None
    lim = _parse_int(req.args.get("limit"))
    if lim is not None and 1 <= lim <= JSONL_MAX_LINES:
        return None
    return (
        f"BLOCKED: '{raw_path}' exceeds {JSONL_MAX_BYTES // 1024} KB ({size} B). "
        f"Read with a StartLine/EndLine (or limit) range of <= {JSONL_MAX_LINES} "
        "lines, or parse with python -X utf8 -I."
    )


def check_payload(payload: Any) -> tuple[bool, str | None]:
    """Evaluate a PreToolUse payload and return (allowed, reason_or_none)."""
    req = payload if isinstance(payload, HookRequest) else parse_request(payload)
    if req.command and match_dangerous_command(req.command):
        return False, REASON_GIT
    if find_secret_in_payload(req):
        return False, REASON_SECRET
    if jsonl_reason := check_large_jsonl_read(req):
        return False, jsonl_reason
    return True, None


def format_response(
    allowed: bool, reason: str | None, client: str
) -> dict[str, Any]:
    """Format the hook JSON response for Claude Code, Codex, or Antigravity."""
    if client == "agy":
        return (
            {"decision": "allow"}
            if allowed
            else {"decision": "deny", "reason": reason}
        )
    if allowed:
        return {}
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint reading PreToolUse JSON from stdin and printing decision."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--client", choices=("agy", "claude", "codex"), default=None)
    ns, _ = parser.parse_known_args(argv)
    try:
        raw = sys.stdin.read().lstrip("\ufeff")
        payload = json.loads(raw) if raw and raw.strip() else {}
    except (json.JSONDecodeError, OSError, UnicodeDecodeError, ValueError):
        payload = {}
    req = parse_request(payload, ns.client)
    allowed, reason = check_payload(req)
    print(json.dumps(format_response(allowed, reason, req.client)))


__all__ = [
    "HookRequest",
    "check_large_jsonl_read",
    "check_payload",
    "find_secret_in_command",
    "find_secret_in_payload",
    "format_response",
    "main",
    "match_dangerous_command",
    "parse_request",
]

if __name__ == "__main__":
    main()
