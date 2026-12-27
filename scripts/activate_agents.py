#!/usr/bin/env python3
"""Activate planned agents in the fleet after an explicit owner YES.

Only read-only agents/permissions/tools are eligible. The script updates
registry/fleet.json, regenerates agents/ and index.html, and updates the summary
counts in registry.json. Without --yes it refuses to change anything.

Usage:
  python scripts/activate_agents.py --all --yes
  python scripts/activate_agents.py --ids muse-01 muse-02 --yes
  python scripts/activate_agents.py --check
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
FLEET = ROOT / "registry" / "fleet.json"
AGENTS_DIR = ROOT / "agents"
INDEX = ROOT / "index.html"
REGISTRY = ROOT / "registry.json"

sys.path.insert(0, str(ROOT / "scripts"))
import build_agents  # noqa: E402
import build_index  # noqa: E402

READ_ONLY_TOOLS = frozenset({"TL-04", "TL-05", "TL-06", "TL-24"})
READ_ONLY_PERMISSIONS = frozenset(
    {"read_registry", "read_audit", "search_registry", "read_backend"}
)
LIVE_STATES = frozenset({"working", "online", "idle"})


class ActivationError(ValueError):
    """Raised when an activation request is unsafe or unapproved."""


def _atomic_write(path: Path, content: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)


def activate(
    fleet: dict[str, Any],
    *,
    all: bool = False,
    ids: list[str] | None = None,
    approved: bool = False,
    live_status: str = "online",
    activated_at: str | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Return a new fleet and activated IDs, or raise ActivationError."""
    if not approved:
        raise ActivationError("explicit owner YES is required (--yes)")
    if live_status not in LIVE_STATES:
        raise ActivationError(f"invalid live_status {live_status!r}")
    if all and ids:
        raise ActivationError("choose either --all or --ids, not both")
    if not all and not ids:
        raise ActivationError("choose --all or --ids")

    agents = fleet.get("agents")
    if not isinstance(agents, list):
        raise ActivationError("fleet.agents must be an array")

    planned = [agent for agent in agents if agent.get("status") == "planned"]
    if all:
        targets = planned
    else:
        wanted = list(ids or [])
        targets = [agent for agent in planned if agent.get("id") in wanted]
        unknown = sorted(set(wanted) - {agent.get("id") for agent in targets})
        if unknown:
            raise ActivationError(f"not a planned agent: {', '.join(unknown)}")

    if not targets:
        raise ActivationError("no planned agents selected")

    for agent in targets:
        if agent.get("requires_yes") is not True:
            raise ActivationError(f"agent {agent.get('id')}: planned agent must require YES")
        if agent.get("live_status") not in (None, ""):
            raise ActivationError(f"agent {agent.get('id')}: planned agent has a live status")
        bad_tools = sorted(set(agent.get("tools", [])) - READ_ONLY_TOOLS)
        bad_permissions = sorted(set(agent.get("permissions", [])) - READ_ONLY_PERMISSIONS)
        if bad_tools:
            raise ActivationError(
                f"agent {agent.get('id')}: non-read-only tools: {', '.join(bad_tools)}"
            )
        if bad_permissions:
            raise ActivationError(
                f"agent {agent.get('id')}: non-read-only permissions: {', '.join(bad_permissions)}"
            )

    result = copy.deepcopy(fleet)
    stamp = activated_at or datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    result_agents = {agent["id"]: agent for agent in result.get("agents", [])}
    activated: list[str] = []
    for source in targets:
        agent = result_agents[source["id"]]
        agent["status"] = "live"
        agent["live_status"] = live_status
        agent["requires_yes"] = False
        agent["activated_at"] = stamp
        activated.append(source["id"])

    counts = result.setdefault("counts", {})
    counts["agents_listed"] = len(result.get("agents", []))
    counts["agents_live"] = sum(
        1 for agent in result.get("agents", []) if agent.get("status") == "live"
    )
    counts["agents_planned"] = sum(
        1 for agent in result.get("agents", []) if agent.get("status") == "planned"
    )
    return result, activated


def _update_registry(fleet: dict[str, Any]) -> None:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    agents = fleet.get("agents", [])
    live = sum(1 for agent in agents if agent.get("status") == "live")
    planned = sum(1 for agent in agents if agent.get("status") == "planned")
    registry["agents"] = {
        "listed": len(agents),
        "live": live,
        "planned": planned,
        "active": f"{live} of {live}" if live else "0 of 0",
    }
    _atomic_write(REGISTRY, json.dumps(registry, indent=2) + "\n")


def write_artifacts(fleet: dict[str, Any]) -> None:
    """Regenerate generated agent/index artifacts and the summary registry."""
    _atomic_write(FLEET, json.dumps(fleet, indent=2, ensure_ascii=False) + "\n")
    agent_files = build_agents.build(fleet)
    index = build_index.build(fleet)
    for rel, content in agent_files.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        _atomic_write(path, content)
    _atomic_write(INDEX, index)
    _update_registry(fleet)


def load_fleet(path: Path = FLEET) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ActivationError(f"fleet not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ActivationError(f"fleet is not valid JSON: {path}: {exc}") from exc


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="activate every planned agent")
    parser.add_argument("--ids", nargs="+", help="activate only these planned agent IDs")
    parser.add_argument("--yes", action="store_true", help="explicit owner approval")
    parser.add_argument("--live-status", default="online", choices=sorted(LIVE_STATES))
    parser.add_argument("--check", action="store_true", help="report current activation state")
    args = parser.parse_args(argv[1:])

    try:
        fleet = load_fleet()
    except ActivationError as exc:
        print(f"ACTIVATION: FAIL\n  - {exc}")
        return 1

    live = sum(1 for agent in fleet.get("agents", []) if agent.get("status") == "live")
    planned = len(fleet.get("agents", [])) - live
    if args.check:
        print(f"ACTIVATION: {live} live / {planned} planned")
        return 0

    if not args.yes:
        print("ACTIVATION: REFUSED\n  explicit owner YES is required (--yes)")
        return 2
    if not args.all and not args.ids:
        print("ACTIVATION: REFUSED\n  choose --all or --ids")
        return 2

    try:
        updated, activated = activate(
            fleet,
            all=args.all,
            ids=args.ids,
            approved=True,
            live_status=args.live_status,
        )
        write_artifacts(updated)
    except ActivationError as exc:
        print(f"ACTIVATION: FAIL\n  - {exc}")
        return 1
    except Exception as exc:  # build/registry failures should not leave a half state
        print(f"ACTIVATION: FAIL\n  - {exc}")
        return 1

    print(f"ACTIVATED: {len(activated)} agents ({', '.join(activated)})")
    print(f"ACTIVATION: now {sum(a.get('status') == 'live' for a in updated['agents'])} live / "
          f"{sum(a.get('status') == 'planned' for a in updated['agents'])} planned")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))