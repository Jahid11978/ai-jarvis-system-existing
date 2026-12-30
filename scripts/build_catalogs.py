#!/usr/bin/env python3
"""Materialize catalog entries from catalogs/source.json and fleet counts.

The registry defines 90 capabilities, 48 protocols, and 60 system parts.
`catalogs/source.json` supplies the names/descriptions; every entry is cataloged
but not live. `--check` verifies the committed build.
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
SOURCE = CATALOG_DIR / "source.json"

KINDS = (
    ("capabilities", "CAP", "capabilities"),
    ("protocols", "PRT", "protocols"),
    ("system_parts", "SYS", "system_parts"),
)


def load_source() -> dict[str, Any] | None:
    try:
        return json.loads(SOURCE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as exc:
        raise ValueError(f"catalog source is not valid JSON: {SOURCE}: {exc}") from exc


def source_items(source: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    if not source:
        return {}
    items = source.get("items")
    if not isinstance(items, dict):
        raise ValueError("catalog source must contain an items object")
    result: dict[str, dict[str, Any]] = {}
    for kind, rows in items.items():
        if not isinstance(rows, list):
            raise ValueError(f"catalog source items.{kind} must be an array")
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str):
                raise ValueError("catalog source entries require string ids")
            if row["id"] in result:
                raise ValueError(f"duplicate catalog source id: {row['id']}")
            result[row["id"]] = row
    return result


def build(fleet: dict[str, Any]) -> dict[str, str]:
    catalogs = fleet.get("unitemized_catalogs", {})
    counts = {
        "capabilities": int(catalogs.get("capabilities", 0)),
        "protocols": int(catalogs.get("protocols", 0)),
        "system_parts": int(catalogs.get("system_parts", 0)),
    }
    if any(value < 0 for value in counts.values()):
        raise ValueError("catalog counts must be non-negative")

    source = load_source()
    items = source_items(source)
    if source:
        expected_counts = {
            "capabilities": sum(1 for row in items.values() if str(row.get("id", "")).startswith("CAP-")),
            "protocols": sum(1 for row in items.values() if str(row.get("id", "")).startswith("PRT-")),
            "system_parts": sum(1 for row in items.values() if str(row.get("id", "")).startswith("SYS-")),
        }
        if expected_counts != counts:
            raise ValueError(f"catalog source counts {expected_counts} != registry counts {counts}")

    files: dict[str, str] = {}
    named = 0
    for key, prefix, folder in KINDS:
        count = counts[key]
        for index in range(1, count + 1):
            rel = f"catalogs/{folder}/{index:03d}.json"
            entry_id = f"{prefix}-{index:03d}"
            entry = items.get(entry_id)
            if entry:
                name = entry.get("name")
                description = entry.get("description")
                if not isinstance(name, str) or not name.strip():
                    raise ValueError(f"catalog source entry lacks a name: {entry_id}")
                if not isinstance(description, str) or not description.strip():
                    raise ValueError(f"catalog source entry lacks a description: {entry_id}")
                payload = {
                    "id": entry_id,
                    "kind": key,
                    "index": index,
                    "status": "cataloged",
                    "name": name,
                    "description": description,
                    "group": entry.get("group"),
                    "live": False,
                    "source": "catalogs/source.json",
                    "note": "Catalog entry from the approved source; not live.",
                }
                named += 1
            else:
                payload = {
                    "id": entry_id,
                    "kind": key,
                    "index": index,
                    "status": "source-required",
                    "name": None,
                    "description": None,
                    "group": None,
                    "live": False,
                    "note": "Catalog slot only; no source data; not counted as live.",
                }
            files[rel] = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    total = sum(counts.values())
    index = {
        "source": "registry/fleet.json + catalogs/source.json",
        "counts": {
            **counts,
            "total": total,
            "scaffolded": total,
            "named": named,
            "live": 0,
        },
        "kinds": {key: f"catalogs/{folder}" for key, _prefix, folder in KINDS},
        "note": "Catalog entries come from catalogs/source.json; none are live.",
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
            if payload.get("live") is not False:
                errors.append(f"catalog slot is live: {rel}")
            if payload.get("status") == "cataloged":
                if not isinstance(payload.get("name"), str) or not payload["name"].strip():
                    errors.append(f"cataloged slot lacks a name: {rel}")
                if not isinstance(payload.get("description"), str) or not payload["description"].strip():
                    errors.append(f"cataloged slot lacks a description: {rel}")
            elif payload.get("status") != "source-required" or payload.get("name") is not None:
                errors.append(f"catalog slot is not source-required or cataloged: {rel}")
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
        index = json.loads((ROOT / "catalogs" / "index.json").read_text(encoding="utf-8"))
        counts_index = index.get("counts", {})
        print(
            f"CATALOG BUILD: PASS ({counts_index.get('named', 0)} cataloged, "
            f"{counts_index.get('live', 0)} live)"
        )
        return 0

    files = build(fleet)
    write(files)
    print(f"CATALOG BUILD: wrote {len(files)} catalog files from registry/fleet.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))