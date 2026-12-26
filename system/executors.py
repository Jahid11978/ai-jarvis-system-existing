"""Read-only executors.

There is intentionally no executor for consequential actions. If a plan needs
one, the engine blocks it rather than guessing.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from . import audit, planner
from .registry import load_fleet

BACKEND = "https://jahids-jarvis-api.mdjahid11978.workers.dev/status"
USER_AGENT = "jahid-system-readonly/1.0"


def registry_counts(fleet: dict, audit_path=None, **kwargs) -> dict:
    return {"ok": True, "kind": "registry.counts", "counts": fleet["counts"]}


def backend_status(audit_path=None, **kwargs) -> dict:
    request = urllib.request.Request(
        BACKEND,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return {
        "ok": True,
        "kind": "backend.status",
        "status_code": response.status,
        "agents": len(payload.get("agents", [])),
        "body": payload,
    }


def _clean_limit(value, default=20, maximum=200) -> int:
    try:
        limit = int(value)
    except (TypeError, ValueError):
        return default
    return max(1, min(maximum, limit))


def registry_search(fleet, audit_path=None, query="", collection="tools", limit=20, **kwargs):
    """Read-only search over one registry collection."""
    if collection not in ("agents", "skills", "tools"):
        return {
            "ok": False,
            "kind": "registry_search",
            "error": "collection must be agents, skills, or tools",
        }
    limit = _clean_limit(limit)
    rows = fleet.get(collection, [])
    needle = str(query or "").strip().lower()
    matches = []
    for row in rows:
        blob = " ".join(
            str(row.get(key, "")) for key in ("id", "name", "category", "status")
        ).lower()
        if not needle or needle in blob:
            matches.append(row)
    return {
        "ok": True,
        "kind": "registry_search",
        "collection": collection,
        "query": str(query or ""),
        "count": len(matches[:limit]),
        "results": matches[:limit],
    }


def activity_log(fleet, audit_path=None, limit=20, **kwargs):
    """Read recent audit entries and fail closed if the chain does not verify."""
    path = Path(audit_path) if audit_path else audit.DEFAULT_AUDIT
    ok, message = audit.verify(path)
    if not ok:
        return {
            "ok": False,
            "kind": "activity_log",
            "verified": False,
            "verify_message": message,
            "count": 0,
            "entries": [],
        }
    entries = audit.recent(path, limit=_clean_limit(limit))
    return {
        "ok": True,
        "kind": "activity_log",
        "verified": True,
        "verify_message": message,
        "count": len(entries),
        "entries": entries,
    }


def audit_verify(fleet, audit_path=None, **kwargs):
    """Verify the audit hash chain."""
    path = Path(audit_path) if audit_path else audit.DEFAULT_AUDIT
    ok, message = audit.verify(path)
    return {"ok": ok, "kind": "audit_verify", "message": message}


def plan_preview(fleet, audit_path=None, goal="", **kwargs):
    """Build a plan without executing it."""
    if not isinstance(goal, str) or not goal.strip():
        return {"ok": False, "kind": "plan_preview", "error": "goal is required"}
    return {"ok": True, "kind": "plan_preview", "plan": planner.build_plan(fleet, goal)}


EXECUTORS = {
    "registry.counts": registry_counts,
    "backend.status": backend_status,
    "registry_search": registry_search,
    "activity_log": activity_log,
    "audit_verify": audit_verify,
    "plan_preview": plan_preview,
}