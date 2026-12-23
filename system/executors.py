"""Read-only executors.

There is intentionally no executor for consequential actions. If a plan needs
one, the engine blocks it rather than guessing.
"""

from __future__ import annotations

import json
import urllib.request

from .registry import load_fleet

BACKEND = "https://jahids-jarvis-api.mdjahid11978.workers.dev/status"
USER_AGENT = "jahid-system-readonly/1.0"


def registry_counts(fleet: dict) -> dict:
    return {"ok": True, "kind": "registry.counts", "counts": fleet["counts"]}


def backend_status() -> dict:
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


EXECUTORS = {
    "registry.counts": registry_counts,
    "backend.status": backend_status,
}