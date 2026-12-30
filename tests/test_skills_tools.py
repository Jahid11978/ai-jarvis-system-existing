"""Skill/tool spec tests: coverage, wired-only read-only tools, and generated files."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_skills_tools  # noqa: E402


class SkillsToolsSpecTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fleet = json.loads((ROOT / "registry" / "fleet.json").read_text(encoding="utf-8"))
        cls.skills = cls.fleet["skills"]
        cls.tools = cls.fleet["tools"]

    def test_counts(self) -> None:
        self.assertEqual(len(self.skills), 27)
        self.assertEqual(len(self.tools), 28)
        self.assertEqual(len(self.skills) + len(self.tools), 55)
        self.assertEqual(len(build_skills_tools.WIRED_TOOLS), 14)

    def test_every_record_has_a_complete_spec(self) -> None:
        for collection in ("skills", "tools"):
            for item in self.fleet[collection]:
                with self.subTest(id=item["id"]):
                    self.assertEqual(item.get("fields_undefined"), [])
                    self.assertTrue(item.get("spec"))
                    spec = json.loads((ROOT / item["spec"]).read_text(encoding="utf-8"))
                    for field in ("purpose", "inputs", "outputs", "validation", "examples",
                                  "permissions", "read_only", "wired", "execution"):
                        self.assertIn(field, spec)
                    self.assertIsInstance(spec["inputs"], list)
                    self.assertIsInstance(spec["outputs"], list)
                    self.assertIsInstance(spec["permissions"], list)
                    self.assertIsInstance(spec["read_only"], bool)
                    self.assertIsInstance(spec["wired"], bool)

    def test_wired_tools_are_read_only_and_correct(self) -> None:
        wired = [item for item in self.tools if item["id"] in build_skills_tools.WIRED_TOOLS]
        self.assertEqual(len(wired), 14)
        self.assertIn("TL-01", {item["id"] for item in wired})
        self.assertIn("TL-03", {item["id"] for item in wired})
        self.assertIn("TL-07", {item["id"] for item in wired})
        self.assertIn("TL-08", {item["id"] for item in wired})
        self.assertIn("TL-11", {item["id"] for item in wired})
        self.assertIn("TL-12", {item["id"] for item in wired})
        self.assertIn("TL-22", {item["id"] for item in wired})
        self.assertIn("TL-25", {item["id"] for item in wired})
        self.assertIn("TL-27", {item["id"] for item in wired})
        for item in wired:
            with self.subTest(tool=item["id"]):
                spec = json.loads((ROOT / item["spec"]).read_text(encoding="utf-8"))
                self.assertTrue(spec["wired"])
                self.assertTrue(spec["read_only"])
                self.assertEqual(spec["execution"], build_skills_tools.WIRED_TOOLS[item["id"]])

    def test_unwired_tools_are_not_claimed_wired(self) -> None:
        for item in self.tools:
            if item["id"] in build_skills_tools.WIRED_TOOLS:
                continue
            with self.subTest(tool=item["id"]):
                spec = json.loads((ROOT / item["spec"]).read_text(encoding="utf-8"))
                self.assertFalse(spec["wired"])

    def test_generated_specs_are_current(self) -> None:
        self.assertEqual(build_skills_tools.check(self.fleet), [])

    def test_index_counts(self) -> None:
        index = json.loads((ROOT / "skills-tools" / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["counts"]["skills"], 27)
        self.assertEqual(index["counts"]["tools"], 28)
        self.assertEqual(index["counts"]["specs"], 55)
        self.assertEqual(index["counts"]["wired_tools"], 14)
        self.assertEqual(index["counts"]["unwired_tools"], 14)
        self.assertEqual(len(index["skills"]), 27)
        self.assertEqual(len(index["tools"]), 28)


if __name__ == "__main__":
    unittest.main()