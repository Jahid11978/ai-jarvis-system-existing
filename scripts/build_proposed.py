#!/usr/bin/env python3
"""Materialize the 120-slot proposed catalog from registry/proposed.json.

The source defines 120 proposed skills across 12 categories with names and
details. This materializes those proposals and a manifest; every proposal stays
not live. `--check` verifies the committed build.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PROPOSED = ROOT / "registry" / "proposed.json"
INDEX = ROOT / "proposed" / "index.json"
SOURCE = ROOT / "proposed" / "source.json"


def load_source(path: Path = PROPOSED) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"proposed source not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"proposed source is not valid JSON: {path}: {exc}") from exc


def load_proposal_source() -> dict[str, Any] | None:
    try:
        return json.loads(SOURCE.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except json.JSONDecodeError as exc:
        raise ValueError(f"proposed source is not valid JSON: {SOURCE}: {exc}") from exc


def source_items(source: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    if not source:
        return {}
    rows = source.get("items")
    if not isinstance(rows, list):
        raise ValueError("proposed source must contain an items array")
    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ValueError("proposed source entries require string ids")
        if row["id"] in result:
            raise ValueError(f"duplicate proposed source id: {row['id']}")
        result[row["id"]] = row
    return result


def build(spec: dict[str, Any]) -> dict[str, str]:
    total = int(spec.get("total_proposed_skills", 0))
    category_count = int(spec.get("categories", 0))
    if total <= 0 or category_count <= 0:
        raise ValueError("proposed total/categories must be positive")
    if total % category_count:
        raise ValueError("proposed skills must divide evenly across categories")

    per_category = total // category_count
    source = load_proposal_source()
    items = source_items(source)
    if source:
        expected_categories = len({row.get("category") for row in items.values() if isinstance(row, dict)})
        if expected_categories != category_count:
            raise ValueError(
                f"proposed source has {expected_categories} categories, registry says {category_count}"
            )

    category_order: list[str] = []
    for row in items.values():
        category = row.get("category")
        if isinstance(category, str) and category.strip() and category not in category_order:
            category_order.append(category)
    category_index_by_name = {category: index + 1 for index, category in enumerate(category_order)}

    files: dict[str, str] = {}
    named = 0
    for index in range(1, total + 1):
        entry_id = f"JAHID11978-{index:03d}"
        entry = items.get(entry_id)
        if entry:
            name = entry.get("name")
            description = entry.get("description")
            category = entry.get("category")
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"proposed source entry lacks a name: {entry_id}")
            if not isinstance(description, str) or not description.strip():
                raise ValueError(f"proposed source entry lacks a description: {entry_id}")
            if not isinstance(category, str) or not category.strip():
                raise ValueError(f"proposed source entry lacks a category: {entry_id}")
            payload = {
                "id": entry_id,
                "category": category,
                "category_index": category_index_by_name.get(category),
                "index": index,
                "status": "proposed — not live",
                "name": name,
                "description": description,
                "live": False,
                "source": "proposed/source.json",
                "promotion_requires": entry.get("promotion_requires", [
                    "owner review",
                    "source validation",
                    "tests",
                    "approval for any side effect",
                ]),
                "note": "Proposed catalog entry from the source; not live.",
            }
            named += 1
        else:
            payload = {
                "id": entry_id,
                "category": f"Proposed Category {((index - 1) // per_category) + 1:02d}",
                "category_index": (index - 1) // per_category + 1,
                "index": index,
                "status": "proposed — not live",
                "name": None,
                "description": None,
                "live": False,
                "note": "Proposed catalog slot; source name/details not itemized; not counted live.",
            }
        files[f"proposed/{entry_id}.json"] = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    category_counts: dict[str, int] = {}
    for row in items.values():
        category = row.get("category")
        if isinstance(category, str) and category.strip():
            category_counts[category] = category_counts.get(category, 0) + 1
    categories = []
    for category, count in category_counts.items():
        matching = [row for row in items.values() if row.get("category") == category]
        ids = sorted(str(row.get("id")) for row in matching)
        categories.append({
            "name": category,
            "count": count,
            "first": ids[0] if ids else "",
            "last": ids[-1] if ids else "",
        })
    categories.sort(key=lambda item: item["name"])
    index = {
        "source": "registry/proposed.json + proposed/source.json",
        "counts": {
            "total": total,
            "scaffolded": total,
            "named": named,
            "live": 0,
            "categories": len(categories),
            "per_category": total // len(categories) if categories else 0,
        },
        "categories": categories,
        "note": "Proposed entries come from proposed/source.json; none are live.",
    }
    files["proposed/index.json"] = json.dumps(index, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return files


def check(spec: dict[str, Any]) -> list[str]:
    try:
        expected = build(spec)
    except ValueError as exc:
        return [str(exc)]

    errors: list[str] = []
    for rel, content in expected.items():
        path = ROOT / rel
        if not path.exists():
            errors.append(f"missing proposed slot/index: {rel}")
        elif path.read_text(encoding="utf-8") != content:
            errors.append(f"stale proposed file: {rel} (run scripts/build_proposed.py)")

    total = int(spec.get("total_proposed_skills", 0))
    category_count = int(spec.get("categories", 0))
    if total and category_count and total % category_count == 0:
        per_category = total // category_count
        for index in range(1, total + 1):
            rel = f"proposed/JAHID11978-{index:03d}.json"
            if not (ROOT / rel).exists():
                continue
            try:
                payload = json.loads((ROOT / rel).read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"invalid proposed slot: {rel}: {exc}")
                continue
            if payload.get("id") != f"JAHID11978-{index:03d}":
                errors.append(f"proposed id mismatch: {rel}")
            if payload.get("live") is not False:
                errors.append(f"proposed slot is live: {rel}")
            if payload.get("status") != "proposed — not live":
                errors.append(f"proposed slot has the wrong status: {rel}")
            if payload.get("status") == "proposed — not live" and payload.get("name") is not None:
                if not isinstance(payload.get("description"), str) or not payload["description"].strip():
                    errors.append(f"proposed cataloged entry lacks a description: {rel}")
    return errors


def write(files: dict[str, str]) -> None:
    for rel, content in files.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def main(argv: list[str]) -> int:
    try:
        spec = load_source()
    except ValueError as exc:
        print(f"PROPOSED BUILD: FAIL\n  - {exc}")
        return 1

    if "--check" in argv[1:]:
        errors = check(spec)
        if errors:
            print("PROPOSED BUILD: FAIL")
            for error in errors[:20]:
                print(f"  - {error}")
            if len(errors) > 20:
                print(f"  ... {len(errors) - 20} more")
            return 1
        index = json.loads((ROOT / "proposed" / "index.json").read_text(encoding="utf-8"))
        counts_index = index.get("counts", {})
        print(
            f"PROPOSED BUILD: PASS ({counts_index.get('named', 0)} proposed, "
            f"{counts_index.get('live', 0)} live)"
        )
        return 0

    files = build(spec)
    write(files)
    print(f"PROPOSED BUILD: wrote {len(files)} proposed files from registry/proposed.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))