#!/usr/bin/env python3
"""Materialize source-required catalog slots from registry/fleet.json.

The registry has counts for capabilities/protocols/system parts but no itemized
source data. This creates deterministic slots (no invented names/details) so the
catalog has a stable manifest; every slot stays source-required and not live.
`--check` verifies the committed build.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
FLEET = ROOT / "registry" / "fleet.json"
CATALOG_DIR = ROOT / "catalogs"
INDEX = CATALOG_DIR / "index.json"

KINDS = (
    ("capabilities", "CAP", "capabilities"),
    ("protocols", "PRT", "protocols"),
    ("system_parts", "SYS", "system_parts"),
)


def build(fleet: dict[str, Any]) -> dict[str, str]:
    catalogs = fleet.get("unitemized_catalogs", {})
    counts = {
        "capabilities": int(catalogs.get("capabilities", 0)),
        "protocols": int(catalogs.get("protocols", 0)),
        "system_parts": int(catalogs.get("system_parts", 0)),
    }
    if any(value < 0 for value in counts.values()):
        raise ValueError("catalog counts must be non-negative")

    files: dict[str, str] = {}
    slots: dict[str, int] = {}
    for key, prefix, folder in KINDS:
        count = counts[key]
        slots[key] = count
        for index in range(1, count + 1):
            rel = f"catalogs/{folder}/{index:03d}.json"
            payload = {
                "id": f"{prefix}-{index:03d}",
                "kind": key,
                "index": index,
                "status": "source-required",
                "name": None,
                "live": False,
                "note": "Catalog slot only; no source data; not counted as live.",
            }
            files[rel] = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    total = sum(counts.values())
    index = {
        "source": "registry/fleet.json",
        "counts": {
            **counts,
            "total": total,
            "scaffolded": total,
            "named": 0,
            "live": 0,
        },
        "kinds": {key: f"catalogs/{folder}" for key, _prefix, folder in KINDS},
        "note": "Slots are deterministic placeholders, not invented catalog entries.",
    }
    files["catalogs/index.json"] = json.dumps(index, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return files


def check(fleet: dict[str, Any]) -> list[str]:
    try:
        expected = build(fleet)
    except ValueError as exc:
        return [str(exc)]

    errors: list[str] = []
    for rel, content in expected.items():
        path = ROOT / rel
        if not path.exists():
            errors.append(f"missing catalog slot/index: {rel}")
        elif path.read_text(encoding="utf-8") != content:
            errors.append(f"stale catalog file: {rel} (run scripts/build_catalogs.py)")

    catalogs = fleet.get("unitemized_catalogs", {})
    for key, prefix, folder in KINDS:
        count = int(catalogs.get(key, 0))
        for index in range(1, count + 1):
            rel = f"catalogs/{folder}/{index:03d}.json"
            if not (ROOT / rel).exists():
                errors.append(f"missing catalog slot: {rel}")
                continue
            try:
                payload = json.loads((ROOT / rel).read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"invalid catalog slot: {rel}: {exc}")
                continue
            if payload.get("id") != f"{prefix}-{index:03d}":
                errors.append(f"catalog id mismatch: {rel}")
            if payload.get("status") != "source-required" or payload.get("name") is not None:
                errors.append(f"catalog slot is not source-required: {rel}")
    return errors


def write(files: dict[str, str]) -> None:
    for rel, content in files.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def load_fleet(path: Path = FLEET) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"fleet not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"fleet is not valid JSON: {path}: {exc}") from exc


def main(argv: list[str]) -> int:
    try:
        fleet = load_fleet()
    except ValueError as exc:
        print(f"CATALOG BUILD: FAIL\n  - {exc}")
        return 1

    if "--check" in argv[1:]:
        errors = check(fleet)
        if errors:
            print("CATALOG BUILD: FAIL")
            for error in errors[:20]:
                print(f"  - {error}")
            if len(errors) > 20:
                print(f"  ... {len(errors) - 20} more")
            return 1
        catalogs = fleet.get("unitemized_catalogs", {})
        total = sum(int(catalogs.get(key, 0)) for key, _prefix, _folder in KINDS)
        print(f"CATALOG BUILD: PASS ({total} source-required slots, 0 named)")
        return 0

    files = build(fleet)
    write(files)
    print(f"CATALOG BUILD: wrote {len(files)} catalog files from registry/fleet.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))