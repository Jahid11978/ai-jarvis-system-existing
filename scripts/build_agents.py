#!/usr/bin/env python3
"""Materialize per-agent specs from registry/fleet.json.

The registry is the source of truth. This script writes agents/<id>.json and
agents/index.json. `--check` verifies the committed build is current and exits
1 on drift or an unsafe spec. It never changes registry status or activation.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
FLEET = ROOT / "registry" / "fleet.json"
AGENTS_DIR = ROOT / "agents"
INDEX = AGENTS_DIR / "index.json"

TEXT_FIELDS = (
    "specialty",
    "scope",
    "prompt",
    "outputs",
    "validation",
    "examples",
)
LIST_FIELDS = ("tools", "permissions")
IDENTITY_FIELDS = ("id", "name", "role", "status", "requires_yes", "live_status")

# The build is deliberately read-only: only tools/permissions that are explicitly
# marked read-only in the fleet may be bound to an agent spec.
READ_ONLY_TOOLS = frozenset({"TL-04", "TL-05", "TL-06", "TL-24"})
READ_ONLY_PERMISSIONS = frozenset(
    {"read_registry", "read_audit", "search_registry", "read_backend"}
)


class AgentSpecError(ValueError):
    """Raised when an agent record cannot be safely built."""


def _text(agent: dict[str, Any], field: str) -> str:
    value = agent.get(field)
    if not isinstance(value, str) or not value.strip():
        raise AgentSpecError(f"agent {agent.get('id')}: {field} must be a non-empty string")
    return value.strip()


def _enum_list(agent: dict[str, Any], field: str, allowed: frozenset[str]) -> list[str]:
    value = agent.get(field)
    if not isinstance(value, list) or not value:
        raise AgentSpecError(f"agent {agent.get('id')}: {field} must be a non-empty array")
    if not all(isinstance(item, str) and item for item in value):
        raise AgentSpecError(f"agent {agent.get('id')}: {field} must contain non-empty strings")
    bad = sorted(set(value) - allowed)
    if bad:
        raise AgentSpecError(
            f"agent {agent.get('id')}: {field} contains non-read-only entries: {bad}"
        )
    return list(value)


def build_spec(agent: dict[str, Any]) -> dict[str, Any]:
    """Return a validated, deterministic spec for one agent."""
    status = agent.get("status")
    if status not in ("live", "planned"):
        raise AgentSpecError(f"agent {agent.get('id')}: status must be live or planned")

    requires_yes = agent.get("requires_yes")
    if status == "planned" and requires_yes is not True:
        raise AgentSpecError(f"agent {agent.get('id')}: planned agent must require YES")
    if status == "live" and requires_yes is not False:
        raise AgentSpecError(f"agent {agent.get('id')}: live agent must not require YES")
    if status == "planned" and agent.get("live_status"):
        raise AgentSpecError(f"agent {agent.get('id')}: planned agent must not have a live_status")

    spec = {field: _text(agent, field) for field in TEXT_FIELDS}
    spec["tools"] = _enum_list(agent, "tools", READ_ONLY_TOOLS)
    spec["permissions"] = _enum_list(agent, "permissions", READ_ONLY_PERMISSIONS)

    identity = {key: agent.get(key) for key in IDENTITY_FIELDS}
    identity = {key: value for key, value in identity.items() if value not in (None, "")}
    return {**identity, **spec}


def build(fleet: dict[str, Any]) -> dict[str, str]:
    """Return relative path -> file content for every generated agent artifact."""
    agents = fleet.get("agents")
    if not isinstance(agents, list) or not agents:
        raise AgentSpecError("fleet.agents must be a non-empty array")

    files: dict[str, str] = {}
    for agent in agents:
        spec = build_spec(agent)
        rel = f"agents/{agent['id']}.json"
        files[rel] = json.dumps(spec, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    live = sum(1 for agent in agents if agent.get("status") == "live")
    planned = sum(1 for agent in agents if agent.get("status") == "planned")
    index = {
        "source": "registry/fleet.json",
        "counts": {"agents": len(agents), "live": live, "planned": planned},
        "agents": [
            {
                "id": agent["id"],
                "name": agent["name"],
                "role": agent["role"],
                "status": agent["status"],
                "requires_yes": agent["requires_yes"],
                "file": f"agents/{agent['id']}.json",
            }
            for agent in agents
        ],
    }
    files["agents/index.json"] = json.dumps(index, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return files


def check(fleet: dict[str, Any]) -> list[str]:
    """Return drift/error messages without writing anything."""
    try:
        expected = build(fleet)
    except AgentSpecError as exc:
        return [str(exc)]

    errors: list[str] = []
    for rel, content in expected.items():
        path = ROOT / rel
        if not path.exists():
            errors.append(f"missing generated agent file: {rel}")
        elif path.read_text(encoding="utf-8") != content:
            errors.append(f"stale generated agent file: {rel} (run scripts/build_agents.py)")
    return errors


def write(files: dict[str, str]) -> None:
    AGENTS_DIR.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def load_fleet(path: Path = FLEET) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise AgentSpecError(f"fleet not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise AgentSpecError(f"fleet is not valid JSON: {path}: {exc}") from exc


def main(argv: list[str]) -> int:
    try:
        fleet = load_fleet()
    except AgentSpecError as exc:
        print(f"AGENT BUILD: FAIL\n  - {exc}")
        return 1

    if "--check" in argv[1:]:
        errors = check(fleet)
        if errors:
            print("AGENT BUILD: FAIL")
            for error in errors:
                print(f"  - {error}")
            return 1
        agents = fleet.get("agents", [])
        live = sum(1 for agent in agents if agent.get("status") == "live")
        planned = sum(1 for agent in agents if agent.get("status") == "planned")
        print(f"AGENT BUILD: PASS ({len(agents)} specs, {live} live / {planned} planned)")
        return 0

    files = build(fleet)
    write(files)
    print(f"AGENT BUILD: wrote {len(files)} generated files from registry/fleet.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))