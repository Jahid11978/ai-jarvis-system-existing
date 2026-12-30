"""Tests for the read-only TL-11 file reader executor and its wiring."""

from __future__ import annotations

import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_skills_tools  # noqa: E402


def load_core():
    spec = importlib.util.spec_from_file_location("jahid_core", ROOT / "ai-jarvis.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules["jahid_core"] = module
    spec.loader.exec_module(module)
    return module


class FileReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.core = load_core()
        cls.fleet = json.loads((ROOT / "registry" / "fleet.json").read_text(encoding="utf-8"))

    def test_reads_allowlisted_project_file(self) -> None:
        result = self.core.file_reader(self.fleet, path="registry/fleet.json")
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["path"], "registry/fleet.json")
        self.assertIn("agents", result["text"].lower())
        self.assertIn("tools", result["text"].lower())
        self.assertFalse(result["truncated"])

    def test_rejects_path_outside_project(self) -> None:
        result = self.core.file_reader(self.fleet, path="../etc/passwd")
        self.assertFalse(result["ok"])
        self.assertIn("outside", result["error"])

    def test_rejects_secret_looking_file(self) -> None:
        result = self.core.file_reader(self.fleet, path=".env")
        self.assertFalse(result["ok"])
        self.assertIn("secret", result["error"])

    def test_rejects_outside_allowlist(self) -> None:
        result = self.core.file_reader(self.fleet, path="registry/fleet.json", allowlist=["scripts"])
        self.assertFalse(result["ok"])
        self.assertIn("allowlist", result["error"])

    def test_tl11_is_wired_read_only_file_reader(self) -> None:
        spec = json.loads((ROOT / "tools" / "TL-11.json").read_text(encoding="utf-8"))
        self.assertTrue(spec["wired"])
        self.assertTrue(spec["read_only"])
        self.assertEqual(spec["execution"], "file_reader")
        self.assertIn("file_reader", self.core.READ_ONLY_EXECUTORS)
        self.assertEqual(build_skills_tools.check(self.fleet), [])


if __name__ == "__main__":
    unittest.main()