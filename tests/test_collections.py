"""Collection tests: all 27 skills grouped 7/7/7/6 with valid canonical specs."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_collections  # noqa: E402


class CollectionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fleet = json.loads((ROOT / "registry" / "fleet.json").read_text(encoding="utf-8"))
        cls.collections = json.loads((ROOT / "collections" / "index.json").read_text(encoding="utf-8"))
        cls.category_indexes = {
            name: json.loads((ROOT / rel).read_text(encoding="utf-8"))
            for name, rel in build_collections.CATEGORIES
        }

    def test_counts(self) -> None:
        counts = self.collections["counts"]
        self.assertEqual(counts["skills"], 27)
        self.assertEqual(counts["Agents"], 7)
        self.assertEqual(counts["Assistants"], 7)
        self.assertEqual(counts["Workers"], 7)
        self.assertEqual(counts["Bots"], 6)
        self.assertEqual(sum(counts[name] for name, _rel in build_collections.CATEGORIES), 27)
        for name, index in self.category_indexes.items():
            self.assertEqual(index["counts"]["skills"], counts[name], name)

    def test_every_skill_appears_exactly_once(self) -> None:
        seen: list[str] = []
        for name, index in self.category_indexes.items():
            for skill in index["skills"]:
                self.assertEqual(skill["category"], name, skill["id"])
                seen.append(skill["id"])
        self.assertEqual(len(seen), len(set(seen)), "duplicate skill IDs across categories")
        self.assertEqual(set(seen), {skill["id"] for skill in self.fleet["skills"]})

    def test_every_skill_has_a_valid_spec(self) -> None:
        for name, index in self.category_indexes.items():
            for skill in index["skills"]:
                with self.subTest(skill=skill["id"]):
                    self.assertEqual(skill["status"], "ready")
                    self.assertEqual(skill["fields_undefined"], [])
                    spec = ROOT / skill["spec"]
                    self.assertTrue(spec.exists(), spec)
                    payload = json.loads(spec.read_text(encoding="utf-8"))
                    self.assertEqual(payload.get("id"), skill["id"])

    def test_generated_indexes_are_current(self) -> None:
        self.assertEqual(build_collections.check(self.fleet), [])


if __name__ == "__main__":
    unittest.main()