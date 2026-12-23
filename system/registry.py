"""Load the single fleet registry."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FLEET_PATH = ROOT / "registry" / "fleet.json"


class RegistryError(Exception):
    """Raised when the registry is missing, malformed or incomplete."""


def load_fleet(path: Path | str = FLEET_PATH) -> dict:
    path = Path(path)
    try:
        with path.open(encoding="utf-8") as handle:
            fleet = json.load(handle)
    except FileNotFoundError as exc:
        raise RegistryError(f"registry not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise RegistryError(f"registry is not valid JSON: {path}: {exc}") from exc

    if fleet.get("schema") != "jahid11978.fleet.v1":
        raise RegistryError("registry schema is not jahid11978.fleet.v1")
    for key in ("agents", "skills", "tools"):
        if not isinstance(fleet.get(key), list):
            raise RegistryError(f"registry.{key} must be a list")
    return fleet


def get_item(fleet: dict, item_id: str):
    for collection in ("agents", "skills", "tools"):
        for item in fleet[collection]:
            if item.get("id") == item_id:
                return item
    return None


def counts(fleet: dict) -> dict:
    return {
        "agents_listed": len(fleet["agents"]),
        "agents_live": sum(1 for a in fleet["agents"] if a.get("status") == "live"),
        "agents_planned": sum(1 for a in fleet["agents"] if a.get("status") == "planned"),
        "skills": len(fleet["skills"]),
        "tools": len(fleet["tools"]),
    }