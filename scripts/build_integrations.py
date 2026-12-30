#!/usr/bin/env python3
"""Build the integration gate index from integrations/source.json.

The 15 unwired tools are grouped by what they need: credentials, owner approval,
or both. This is a read-only readiness manifest; it does not call external services.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "integrations" / "source.json"
INDEX = ROOT / "integrations" / "index.json"
FLEET = ROOT / "registry" / "fleet.json"


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"missing: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON: {path}: {exc}") from exc


def build(fleet: dict[str, Any]) -> dict[str, str]:
    source = load_json(SOURCE)
    entries = source.get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError("integrations source entries must be a non-empty array")

    tools = {tool["id"]: tool for tool in fleet.get("tools", [])}
    seen: set[str] = set()
    counts = {
        "total": 0,
        "wired": 0,
        "gated": 0,
        "needs_credentials": 0,
        "needs_approval": 0,
        "needs_both": 0,
        "blocked_no_executor": 0,
    }
    for entry in entries:
        tool_id = entry.get("id")
        if not isinstance(tool_id, str) or tool_id not in tools:
            raise ValueError(f"unknown tool in integrations source: {tool_id!r}")
        if tool_id in seen:
            raise ValueError(f"duplicate integration entry: {tool_id}")
        seen.add(tool_id)
        tool = tools[tool_id]
        if tool.get("executor") or tool.get("read_only"):
            raise ValueError(f"{tool_id} is already wired/read-only; it should not be in the gate")
        status = entry.get("status")
        if status not in {"needs_credentials", "needs_approval", "blocked_no_executor"}:
            raise ValueError(f"{tool_id}: invalid integration status {status!r}")
        counts["total"] += 1
        counts["gated"] += 1
        if status == "needs_credentials":
            counts["needs_credentials"] += 1
        elif status == "needs_approval":
            counts["needs_approval"] += 1
        else:
            counts["blocked_no_executor"] += 1
        approval = str(entry.get("approval", ""))
        credentials = bool(entry.get("credentials"))
        if "credentials" in approval.lower() or (credentials and "owner" in approval.lower()):
            counts["needs_both"] += 1

    index = {
        "source": "integrations/source.json",
        "counts": counts,
        "note": "Read-only gate for unwired tools; no external call is made until credentials/approval and an executor exist.",
    }
    return {str(INDEX.relative_to(ROOT)): json.dumps(index, indent=2, sort_keys=True, ensure_ascii=False) + "\n"}


def check(fleet: dict[str, Any]) -> list[str]:
    try:
        expected = build(fleet)
    except ValueError as exc:
        return [str(exc)]
    errors: list[str] = []
    path = ROOT / "integrations" / "index.json"
    if not path.exists():
        return [f"missing integration gate index: {path.relative_to(ROOT)}"]
    actual = json.loads(path.read_text(encoding="utf-8"))
    if actual != json.loads(expected[str(INDEX.relative_to(ROOT))]):
        errors.append("stale integration gate index (run scripts/build_integrations.py)")
    return errors


def main(argv: list[str]) -> int:
    try:
        fleet = load_json(FLEET)
        files = build(fleet)
    except ValueError as exc:
        print("INTEGRATION BUILD: FAIL")
        print(f"  - {exc}")
        return 1
    if "--check" in argv[1:]:
        errors = check(fleet)
        if errors:
            print("INTEGRATION BUILD: FAIL")
            for error in errors[:20]:
                print(f"  - {error}")
            return 1
        counts = json.loads(INDEX.read_text(encoding="utf-8"))["counts"]
        print(
            "INTEGRATION BUILD: PASS "
            f"({counts['gated']} gated: {counts['needs_credentials']} credentials, "
            f"{counts['needs_approval']} approval, {counts['blocked_no_executor']} blocked)"
        )
        return 0
    for rel, content in files.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print("INTEGRATION BUILD: wrote integrations/index.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))