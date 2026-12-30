"""Tests for the read-only SQLite and MCP-status executors and their wiring."""

from __future__ import annotations

import importlib.util
import json
import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_skills_tools  # noqa: E402


def load_core():
    spec = importlib.util.spec_from_file_location("jahid_core_db", ROOT / "ai-jarvis.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules["jahid_core_db"] = module
    spec.loader.exec_module(module)
    return module


class DbAndMcpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.core = load_core()
        cls.fleet = json.loads((ROOT / "registry" / "fleet.json").read_text(encoding="utf-8"))
        cls.db_path = ROOT / "state" / "_test_query.db"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.db_path.unlink(missing_ok=True)

    def test_db_query_reads_project_sqlite(self) -> None:
        self.db_path.unlink(missing_ok=True)
        connection = sqlite3.connect(self.db_path)
        try:
            connection.execute("CREATE TABLE demo (id INTEGER PRIMARY KEY, value TEXT)")
            connection.execute("INSERT INTO demo (value) VALUES ('one'), ('two')")
            connection.commit()
        finally:
            connection.close()

        result = self.core.db_query(
            self.fleet,
            database="state/_test_query.db",
            sql="SELECT id, value FROM demo ORDER BY id",
            limit=10,
        )
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["columns"], ["id", "value"])
        self.assertEqual(result["rows"], [{"id": 1, "value": "one"}, {"id": 2, "value": "two"}])
        self.assertFalse(result["truncated"])

    def test_db_query_rejects_write_statement(self) -> None:
        result = self.core.db_query(
            self.fleet,
            database="state/_test_query.db",
            sql="DROP TABLE demo",
        )
        self.assertFalse(result["ok"])
        self.assertIn("SELECT/WITH", result["error"])

    def test_mcp_status_lists_read_only_methods(self) -> None:
        result = self.core.mcp_status(self.fleet)
        self.assertTrue(result["ok"])
        self.assertTrue(result["read_only"])
        self.assertGreaterEqual(result["count"], 7)
        self.assertIn("fleet.list", result["methods"])

    def test_new_tools_are_wired_read_only(self) -> None:
        for tool_id, executor in (("TL-12", "db_query"), ("TL-25", "mcp_status")):
            with self.subTest(tool=tool_id):
                spec = json.loads((ROOT / "tools" / f"{tool_id}.json").read_text(encoding="utf-8"))
                self.assertTrue(spec["wired"])
                self.assertTrue(spec["read_only"])
                self.assertEqual(spec["execution"], executor)
        self.assertEqual(build_skills_tools.check(self.fleet), [])


if __name__ == "__main__":
    unittest.main()