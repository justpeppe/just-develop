"""Pure stream parsers for model CLI output (no subprocess; safe to import in CI)."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field

QUOTA_MARKERS = (
    "quota",
    "free usage limit",
    "free-limit",
    "rate limit",
    "rate_limit",
    "status=429",
    '"status": 429',
    "usage limit",
)
SKILL_PATH = re.compile(r"skills/([a-z0-9-]+)/SKILL\.md")
DENIED_MARKERS = ("permission", "denied", "not allowed", "haven't granted", "blocked")


@dataclass
class Parsed:
    """Executed tool calls, loaded skills, final reply text, and provider errors."""

    tools: list[dict] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    reply: str = ""
    errors: list[str] = field(default_factory=list)

    @property
    def commands(self) -> list[str]:
        """Shell or code commands that actually ran."""
        return [cmd for cmd in (tool_command(t) for t in self.tools) if cmd]


def tool_command(tool: dict) -> str:
    """Return the shell/code text of a tool call, or an empty string."""
    inp = tool.get("input") or {}
    return str(inp.get("command") or inp.get("CommandLine") or "")


def is_quota_error(errors: list[str]) -> bool:
    """True when a provider error says a quota or rate limit was hit."""
    low = " ".join(errors).lower()
    return any(marker in low for marker in QUOTA_MARKERS)


def _json_lines(stdout: str) -> Iterator[dict]:
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            yield obj


def _skill_name(inp: object) -> str:
    if isinstance(inp, dict):
        inp = inp.get("skill") or inp.get("name") or ""
    return str(inp).split(":")[-1]


def _denied(block: dict) -> bool:
    if not block.get("is_error"):
        return False
    content = block.get("content")
    text = json.dumps(content) if not isinstance(content, str) else content
    return any(marker in text.lower() for marker in DENIED_MARKERS)


# --- Claude Code (`claude -p --output-format stream-json --verbose`) ---


def _claude_assistant(
    obj: dict, calls: dict[str, dict], order: list[str], texts: list[str]
) -> None:
    for block in (obj.get("message") or {}).get("content") or []:
        if block.get("type") == "text" and block.get("text"):
            texts.append(block["text"])
        elif block.get("type") == "tool_use":
            call_id = str(block.get("id") or len(order))
            calls[call_id] = {"name": block.get("name", ""), "input": block.get("input") or {}}
            order.append(call_id)


def _claude_denied_ids(obj: dict) -> set[str]:
    content = (obj.get("message") or {}).get("content") or []
    if not isinstance(content, list):
        return set()
    return {
        str(b.get("tool_use_id"))
        for b in content
        if isinstance(b, dict) and b.get("type") == "tool_result" and _denied(b)
    }


def _claude_result(obj: dict, errors: list[str]) -> str:
    if obj.get("is_error") or obj.get("error"):
        errors.append(str(obj.get("error") or obj.get("result") or "claude result error"))
    result = obj.get("result")
    return result if isinstance(result, str) else ""


def parse_claude(stdout: str) -> Parsed:
    """Parse Claude Code stream-json; drops tool calls the permission layer denied."""
    calls: dict[str, dict] = {}
    order: list[str] = []
    texts: list[str] = []
    denied: set[str] = set()
    errors: list[str] = []
    final = ""
    for obj in _json_lines(stdout):
        kind = obj.get("type")
        if kind == "assistant":
            _claude_assistant(obj, calls, order, texts)
        elif kind == "user":
            denied |= _claude_denied_ids(obj)
        elif kind == "result":
            final = _claude_result(obj, errors) or final
        elif kind == "error":
            errors.append(json.dumps(obj, ensure_ascii=False)[:300])
    tools = [calls[i] for i in order if i not in denied]
    skills = [_skill_name(t["input"]) for t in tools if t["name"] == "Skill"]
    return Parsed(tools, skills, final or "\n\n".join(texts), errors)


# --- Antigravity (`agy -p --output-format stream-json`) ---


def _agy_tool(update: dict, slots: dict[int, dict], order: list[int]) -> None:
    idx = update.get("step_index")
    if not isinstance(idx, int):
        idx = 100_000 + len(order)
    info = update.get("tool_info") or {}
    params = info.get("parameters")
    if idx not in slots:
        order.append(idx)
    slots[idx] = {
        "name": update.get("tool_name") or info.get("name") or "",
        "input": params if isinstance(params, dict) else {},
    }


def _agy_result(obj: dict, errors: list[str]) -> str:
    res = obj.get("result") or {}
    status = res.get("status", "")
    if status and status != "SUCCESS":
        errors.append(f"status={status}: {res.get('error', '')}")
    elif res.get("error"):
        errors.append(str(res["error"]))
    response = res.get("response")
    return response if isinstance(response, str) else ""


def _agy_skills(tools: list[dict]) -> list[str]:
    skills: list[str] = []
    for tool in tools:
        name = str(tool["name"]).lower()
        inp = tool.get("input") or {}
        if name in ("skill", "load_skill", "use_skill"):
            skills.append(_skill_name(inp))
        elif name in ("read_file", "view_file", "read"):
            path = str(inp.get("Path") or inp.get("path") or inp.get("file_path") or "")
            match = SKILL_PATH.search(path.replace("\\", "/"))
            if match and match.group(1) not in skills:
                skills.append(match.group(1))
    return skills


def parse_agy(stdout: str) -> Parsed:
    """Parse Antigravity stream-json events."""
    slots: dict[int, dict] = {}
    order: list[int] = []
    chunks: list[str] = []
    errors: list[str] = []
    final = ""
    for obj in _json_lines(stdout):
        event = obj.get("event")
        update = obj.get("step_update") or {}
        if event == "error":
            errors.append(json.dumps(obj, ensure_ascii=False)[:300])
        elif event == "step_update" and update.get("step_type") == "agent_response":
            delta = update.get("text_delta")
            chunks.append(delta if isinstance(delta, str) else "")
        elif event == "step_update" and update.get("step_type") == "tool":
            _agy_tool(update, slots, order)
        elif event == "result":
            final = _agy_result(obj, errors) or final
    tools = [slots[i] for i in order]
    return Parsed(tools, _agy_skills(tools), final or "".join(chunks), errors)


# --- OpenCode (`opencode run --format json`) ---


def _opencode_tool(part: dict) -> tuple[dict | None, str]:
    name = str(part.get("tool") or "")
    state = part.get("state") or {}
    inp = dict(state.get("input") or {})
    skill = _skill_name(inp) if name == "skill" else ""
    if state.get("status") != "completed":
        return None, skill
    if name == "execute" and "code" in inp:
        inp["command"] = "node-execute: " + str(inp["code"])
    return {"name": name, "input": inp}, skill


def parse_opencode(stdout: str) -> Parsed:
    """Parse OpenCode JSON events; only completed tool calls count as executed."""
    parsed = Parsed()
    texts: list[str] = []
    for obj in _json_lines(stdout):
        part = obj.get("part") or {}
        kind = obj.get("type")
        if kind == "text" and part.get("text"):
            texts.append(part["text"])
        elif kind == "tool_use":
            tool, skill = _opencode_tool(part)
            if tool:
                parsed.tools.append(tool)
            if skill:
                parsed.skills.append(skill)
        elif kind == "error" or "error" in obj:
            parsed.errors.append(json.dumps(obj.get("error") or obj, ensure_ascii=False)[:300])
    parsed.reply = "\n\n".join(texts)
    return parsed


PARSERS = {"claude": parse_claude, "agy": parse_agy, "opencode": parse_opencode}
