"""Proposed catalog tests: 120 source-backed proposals across 12 groups, none live."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_proposed  # noqa: E402


class ProposedCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.spec = json.loads((ROOT / "registry" / "proposed.json").read_text(encoding="utf-8"))
        cls.index = json.loads((ROOT / "proposed" / "index.json").read_text(encoding="utf-8"))

    def test_counts(self) -> None:
        counts = self.index["counts"]
        self.assertEqual(counts["total"], 120)
        self.assertEqual(counts["scaffolded"], 120)
        self.assertEqual(counts["named"], 120)
        self.assertEqual(counts["live"], 0)
        self.assertEqual(counts["categories"], 12)
        self.assertEqual(counts["per_category"], 10)
        self.assertEqual(self.spec["categories"], 12)

    def test_every_slot_is_source_required(self) -> None:
        for index in range(1, 121):
            path = ROOT / "proposed" / f"JAHID11978-{index:03d}.json"
            with self.subTest(index=index):
                payload = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(payload["id"], f"JAHID11978-{index:03d}")
                self.assertEqual(payload["index"], index)
                self.assertEqual(payload["status"], "proposed — not live")
                self.assertIsInstance(payload["name"], str)
                self.assertTrue(payload["name"].strip())
                self.assertIsInstance(payload["description"], str)
                self.assertTrue(payload["description"].strip())
                self.assertNotEqual(payload["category"], f"Proposed Category {(index - 1) // 10 + 1:02d}")
                self.assertFalse(payload["live"])
                self.assertEqual(payload["category_index"], (index - 1) // 10 + 1)
                self.assertTrue(payload["promotion_requires"])

    def test_index_categories_and_ranges(self) -> None:
        self.assertEqual(len(self.index["categories"]), 12)
        for category in self.index["categories"]:
            self.assertEqual(category["count"], 10)
            first = int(category["first"].split("-")[-1])
            last = int(category["last"].split("-")[-1])
            self.assertEqual(last - first + 1, 10)

    def test_generated_slots_are_current(self) -> None:
        self.assertEqual(build_proposed.check(self.spec), [])

    def test_categories_are_named(self) -> None:
        self.assertEqual(len(self.index["categories"]), 12)
        for category in self.index["categories"]:
            self.assertTrue(category["name"].strip())
            self.assertNotEqual(category["name"], f"Proposed Category {category.get('category_index', 0):02d}" if "category_index" in category else "")
            self.assertEqual(category["count"], 10)


if __name__ == "__main__":
    unittest.main()