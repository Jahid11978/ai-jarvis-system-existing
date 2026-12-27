"""Proposed catalog tests: 120 source-required slots across 12 groups, none live."""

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
        self.assertEqual(counts["named"], 0)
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
                self.assertIsNone(payload["name"])
                self.assertFalse(payload["live"])
                self.assertEqual(payload["category_index"], (index - 1) // 10 + 1)

    def test_index_categories_and_ranges(self) -> None:
        self.assertEqual(len(self.index["categories"]), 12)
        for category in self.index["categories"]:
            self.assertEqual(category["count"], 10)
            first = int(category["first"].split("-")[-1])
            last = int(category["last"].split("-")[-1])
            self.assertEqual(last - first + 1, 10)

    def test_generated_slots_are_current(self) -> None:
        self.assertEqual(build_proposed.check(self.spec), [])


if __name__ == "__main__":
    unittest.main()