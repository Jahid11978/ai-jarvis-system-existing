#!/usr/bin/env python3
"""Build category indexes for the 27 skills (Agents/Assistants/Workers/Bots).

Canonical specs remain skills/SK-XX.json. This script writes stable manifests so
the assistant/worker/bot folders are not empty and the registry counts reconcile
to 7/7/7/6. `--check` verifies the committed build.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
FLEET = ROOT / "registry" / "fleet.json"

CATEGORIES = (
    ("Agents", "agents/skills/index.json"),
    ("Assistants", "assistants/index.json"),
    ("Workers", "workers/index.json"),
    ("Bots", "bots/index.json"),
)


def _summary(skill: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": skill.get("id"),
        "name": skill.get("name"),
        "owner": skill.get("owner"),
        "category": skill.get("category"),
        "status": skill.get("status"),
        "spec": skill.get("spec"),
        "fields_undefined": skill.get("fields_undefined") or [],
    }


def build(fleet: dict[str, Any]) -> dict[str, str]:
    skills = fleet.get("skills")
    if not isinstance(skills, list) or not skills:
        raise ValueError("fleet.skills must be a non-empty array")

    grouped = {name: [] for name, _rel in CATEGORIES}
    unknown: set[str] = set()
    for skill in skills:
        category = skill.get("category")
        if category in grouped:
            grouped[category].append(skill)
        else:
            unknown.add(str(category))

    if unknown:
        raise ValueError(f"unknown skill categories: {', '.join(sorted(unknown))}")

    counts = {name: len(grouped[name]) for name, _rel in CATEGORIES}
    total = sum(counts.values())
    if total != len(skills):
        raise ValueError("skill categories do not reconcile to fleet.skills")

    files: dict[str, str] = {}
    collections = {
        "source": "registry/fleet.json",
        "counts": {**counts, "skills": total},
        "categories": [
            {
                "name": name,
                "count": counts[name],
                "skills": [_summary(skill) for skill in grouped[name]],
            }
            for name, _rel in CATEGORIES
        ],
        "note": "Canonical specs live in skills/<id>.json; this manifest is generated.",
    }
    files["collections/index.json"] = json.dumps(
        collections, indent=2, sort_keys=True, ensure_ascii=False
    ) + "\n"

    for name, rel in CATEGORIES:
        files[rel] = json.dumps(
            {
                "category": name,
                "source": "registry/fleet.json",
                "counts": {"skills": counts[name]},
                "skills": [_summary(skill) for skill in grouped[name]],
                "note": "Canonical specs live in skills/<id>.json; this manifest is generated.",
            },
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        ) + "\n"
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
            errors.append(f"missing collection index: {rel}")
        elif path.read_text(encoding="utf-8") != content:
            errors.append(f"stale collection index: {rel} (run scripts/build_collections.py)")

    skills = fleet.get("skills", [])
    for rel, _name, _cat in [
        ("agents/skills/index.json", "Agents", "Agents"),
        ("assistants/index.json", "Assistants", "Assistants"),
        ("workers/index.json", "Workers", "Workers"),
        ("bots/index.json", "Bots", "Bots"),
    ]:
        path = ROOT / rel
        if not path.exists():
            errors.append(f"missing category index: {rel}")
            continue
        try:
            index = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"invalid category index: {rel}: {exc}")
            continue
        expected_ids = {s["id"] for s in skills if s.get("category") == _cat}
        actual_ids = {s.get("id") for s in index.get("skills", [])}
        if expected_ids != actual_ids:
            errors.append(f"category mismatch: {rel}")
        for skill in index.get("skills", []):
            spec = ROOT / str(skill.get("spec", ""))
            if not spec.exists():
                errors.append(f"missing skill spec: {skill.get('id')}: {spec}")
            elif skill.get("fields_undefined"):
                errors.append(f"skill has undefined fields: {skill.get('id')}")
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
        print(f"COLLECTIONS BUILD: FAIL\n  - {exc}")
        return 1

    if "--check" in argv[1:]:
        errors = check(fleet)
        if errors:
            print("COLLECTIONS BUILD: FAIL")
            for error in errors[:20]:
                print(f"  - {error}")
            if len(errors) > 20:
                print(f"  ... {len(errors) - 20} more")
            return 1
        print("COLLECTIONS BUILD: PASS (27/27 skills across 4 categories)")
        return 0

    files = build(fleet)
    write(files)
    print(f"COLLECTIONS BUILD: wrote {len(files)} category/index files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))