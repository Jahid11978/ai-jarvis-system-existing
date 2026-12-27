#!/usr/bin/env python3
"""Materialize the 120-slot proposed catalog from registry/proposed.json.

The source defines 120 proposed skills across 12 categories but does not itemize
names/details. This creates deterministic source-required slots (no invented
names) and a manifest; every slot stays proposed/not live. `--check` verifies
the committed build.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PROPOSED = ROOT / "registry" / "proposed.json"
INDEX = ROOT / "proposed" / "index.json"


def load_source(path: Path = PROPOSED) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"proposed source not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"proposed source is not valid JSON: {path}: {exc}") from exc


def build(spec: dict[str, Any]) -> dict[str, str]:
    total = int(spec.get("total_proposed_skills", 0))
    category_count = int(spec.get("categories", 0))
    if total <= 0 or category_count <= 0:
        raise ValueError("proposed total/categories must be positive")
    if total % category_count:
        raise ValueError("proposed skills must divide evenly across categories")

    per_category = total // category_count
    files: dict[str, str] = {}
    for index in range(1, total + 1):
        category_index = (index - 1) // per_category + 1
        rel = f"proposed/JAHID11978-{index:03d}.json"
        payload = {
            "id": f"JAHID11978-{index:03d}",
            "category": f"Proposed Category {category_index:02d}",
            "category_index": category_index,
            "index": index,
            "status": "proposed — not live",
            "name": None,
            "live": False,
            "note": "Proposed catalog slot; source name/details not itemized; not counted live.",
        }
        files[rel] = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    categories = [
        {
            "name": f"Proposed Category {index:02d}",
            "count": per_category,
            "first": f"JAHID11978-{(index - 1) * per_category + 1:03d}",
            "last": f"JAHID11978-{index * per_category:03d}",
        }
        for index in range(1, category_count + 1)
    ]
    index = {
        "source": "registry/proposed.json",
        "counts": {
            "total": total,
            "scaffolded": total,
            "named": 0,
            "live": 0,
            "categories": category_count,
            "per_category": per_category,
        },
        "categories": categories,
        "note": "Slots are deterministic placeholders, not invented catalog entries.",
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
            if payload.get("status") != "proposed — not live" or payload.get("name") is not None:
                errors.append(f"proposed slot is not source-required: {rel}")
            if payload.get("live") is not False:
                errors.append(f"proposed slot is live: {rel}")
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
        print("PROPOSED BUILD: PASS (120 source-required slots, 0 named)")
        return 0

    files = build(spec)
    write(files)
    print(f"PROPOSED BUILD: wrote {len(files)} proposed files from registry/proposed.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))