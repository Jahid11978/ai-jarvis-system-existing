"""Tests for the read-only integration gate manifest."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_integrations  # noqa: E402


class IntegrationGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fleet = json.loads((ROOT / "registry" / "fleet.json").read_text(encoding="utf-8"))
        cls.index = json.loads((ROOT / "integrations" / "index.json").read_text(encoding="utf-8"))
        cls.source = json.loads((ROOT / "integrations" / "source.json").read_text(encoding="utf-8"))

    def test_counts_and_gate(self) -> None:
        counts = self.index["counts"]
        self.assertEqual(counts["total"], 20)
        self.assertEqual(counts["gated"], 20)
        self.assertEqual(counts["wired"], 0)
        self.assertEqual(counts["needs_credentials"] + counts["needs_approval"] + counts["blocked_no_executor"], 20)
        self.assertEqual(build_integrations.check(self.fleet), [])

    def test_entries_match_unwired_tools(self) -> None:
        wired = {tool["id"] for tool in self.fleet["tools"] if tool.get("executor") or tool.get("read_only")}
        gated = {entry["id"] for entry in self.source["entries"]}
        self.assertEqual(len(gated), 20)
        self.assertEqual(gated & wired, set())
        self.assertEqual(gated, {tool["id"] for tool in self.fleet["tools"] if tool["id"] not in wired})

    def test_entries_have_approval_and_no_live_state(self) -> None:
        for entry in self.source["entries"]:
            with self.subTest(tool=entry["id"]):
                self.assertIn(entry["status"], {"needs_credentials", "needs_approval", "blocked_no_executor"})
                self.assertIsInstance(entry["approval"], str)
                self.assertTrue(entry["approval"].strip())
                self.assertFalse(entry.get("live", False))
                self.assertIsNone(entry.get("executor"))


if __name__ == "__main__":
    unittest.main()