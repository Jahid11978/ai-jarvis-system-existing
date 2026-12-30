"""Catalog tests: 198 source-backed entries, none live."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_catalogs  # noqa: E402


class CatalogSlotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fleet = json.loads((ROOT / "registry" / "fleet.json").read_text(encoding="utf-8"))
        cls.index = json.loads((ROOT / "catalogs" / "index.json").read_text(encoding="utf-8"))

    def test_counts_and_index(self) -> None:
        counts = self.fleet["unitemized_catalogs"]
        self.assertEqual(counts["capabilities"], 90)
        self.assertEqual(counts["protocols"], 48)
        self.assertEqual(counts["system_parts"], 60)
        self.assertEqual(self.index["counts"]["total"], 198)
        self.assertEqual(self.index["counts"]["scaffolded"], 198)
        self.assertEqual(self.index["counts"]["named"], 198)
        self.assertEqual(self.index["counts"]["live"], 0)

    def test_every_slot_is_cataloged_not_live(self) -> None:
        for key, prefix, folder in build_catalogs.KINDS:
            expected_count = int(self.fleet["unitemized_catalogs"][key])
            files = sorted((ROOT / "catalogs" / folder).glob("*.json"))
            self.assertEqual(len(files), expected_count, key)
            for index, path in enumerate(files, start=1):
                with self.subTest(kind=key, index=index):
                    payload = json.loads(path.read_text(encoding="utf-8"))
                    self.assertEqual(payload["id"], f"{prefix}-{index:03d}")
                    self.assertEqual(payload["kind"], key)
                    self.assertEqual(payload["index"], index)
                    self.assertEqual(payload["status"], "cataloged")
                    self.assertIsInstance(payload["name"], str)
                    self.assertTrue(payload["name"].strip())
                    self.assertIsInstance(payload["description"], str)
                    self.assertTrue(payload["description"].strip())
                    self.assertEqual(payload["source"], "catalogs/source.json")
                    self.assertFalse(payload["live"])

    def test_generated_slots_are_current(self) -> None:
        self.assertEqual(build_catalogs.check(self.fleet), [])

    def test_cataloged_entries_are_not_live(self) -> None:
        for key, _prefix, folder in build_catalogs.KINDS:
            for path in (ROOT / "catalogs" / folder).glob("*.json"):
                with self.subTest(kind=key, path=path.name):
                    payload = json.loads(path.read_text(encoding="utf-8"))
                    self.assertEqual(payload["status"], "cataloged")
                    self.assertIsInstance(payload["name"], str)
                    self.assertTrue(payload["name"].strip())
                    self.assertFalse(payload["live"])


if __name__ == "__main__":
    unittest.main()