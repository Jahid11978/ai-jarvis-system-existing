"""Tests for the safe read-only tool subset and its wiring."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_skills_tools  # noqa: E402


def load_core():
    spec = importlib.util.spec_from_file_location("jahid_core_readonly", ROOT / "ai-jarvis.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules["jahid_core_readonly"] = module
    spec.loader.exec_module(module)
    return module


class ReadonlyToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.core = load_core()
        cls.fleet = json.loads((ROOT / "registry" / "fleet.json").read_text(encoding="utf-8"))

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.analytics_path = ROOT / "state" / "_test_analytics.csv"
        self.analytics_path.unlink(missing_ok=True)
        self.addCleanup(self.analytics_path.unlink, missing_ok=True)

    def test_new_tools_are_wired_read_only(self) -> None:
        expected = {
            "TL-01": "command_preview",
            "TL-03": "agent_inspect",
            "TL-07": "github_read",
            "TL-08": "analytics_read",
            "TL-22": "report_preview",
            "TL-27": "sdk_surface",
        }
        for tool_id, executor in expected.items():
            with self.subTest(tool=tool_id):
                spec = json.loads((ROOT / "tools" / f"{tool_id}.json").read_text(encoding="utf-8"))
                self.assertTrue(spec["wired"])
                self.assertTrue(spec["read_only"])
                self.assertEqual(spec["execution"], executor)
        self.assertEqual(build_skills_tools.check(self.fleet), [])

    def test_agent_inspect_lists_and_does_not_activate(self) -> None:
        listed = self.core.agent_inspect(self.fleet)
        self.assertTrue(listed["ok"])
        self.assertEqual(listed["count"], 20)
        self.assertFalse(listed["agents"][0].get("activated_by_ai", False))

        one = self.core.agent_inspect(self.fleet, agent_id=listed["agents"][0]["id"])
        self.assertTrue(one["ok"])
        self.assertEqual(one["count"], 1)
        self.assertEqual(one["agents"][0]["id"], listed["agents"][0]["id"])

        missing = self.core.agent_inspect(self.fleet, agent_id="does-not-exist")
        self.assertFalse(missing["ok"])
        self.assertIn("not found", missing["error"])

    def test_command_preview_is_read_only_and_fail_closed(self) -> None:
        read = self.core.command_preview(self.fleet, command="check registry")
        self.assertTrue(read["ok"], read)
        self.assertEqual(read["risk"], "read")
        self.assertFalse(read["requires_yes"])
        self.assertFalse(read["executable"])

        consequential = self.core.command_preview(self.fleet, command="rm -rf /tmp/demo")
        self.assertTrue(consequential["ok"])
        self.assertEqual(consequential["risk"], "consequential")
        self.assertTrue(consequential["requires_yes"])
        self.assertTrue(consequential["blocked"])

        unknown = self.core.command_preview(self.fleet, command="frobnicate --now")
        self.assertEqual(unknown["risk"], "unclassified")
        self.assertTrue(unknown["requires_yes"])
        self.assertTrue(unknown["blocked"])

        empty = self.core.command_preview(self.fleet, command="   ")
        self.assertFalse(empty["ok"])
        self.assertIn("command is empty", empty["error"])

    def test_analytics_reads_csv_and_returns_chart_data(self) -> None:
        self.analytics_path.write_text(
            "name,score\nalpha,10\nbeta,30\ngamma,20\n",
            encoding="utf-8",
        )
        result = self.core.analytics_read(
            self.fleet,
            source="state/_test_analytics.csv",
            chart="bar",
            limit=100,
        )
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["row_count"], 3)
        self.assertEqual(result["columns"], ["name", "score"])
        self.assertEqual(result["summary"]["score"]["min"], 10)
        self.assertEqual(result["summary"]["score"]["max"], 30)
        self.assertAlmostEqual(result["summary"]["score"]["mean"], 20)
        self.assertEqual(result["chart"]["column"], "score")
        self.assertEqual(result["chart"]["values"], [10, 30, 20])

    def test_analytics_rejects_missing_source(self) -> None:
        result = self.core.analytics_read(self.fleet, source="state/_missing.csv")
        self.assertFalse(result["ok"])
        self.assertIn("not a file", result["error"])

    def test_report_preview_builds_local_draft(self) -> None:
        data = json.dumps(
            {
                "title": "Verification draft",
                "metrics": [
                    {"name": "tests", "value": 87},
                    {"name": "wired_tools", "value": 13},
                ],
            }
        )
        result = self.core.report_preview(
            self.fleet,
            data=data,
            template="summary",
            audience="owner",
        )
        self.assertTrue(result["ok"], result)
        self.assertIn("Verification draft", result["report"])
        self.assertIn("- tests: 87", result["report"])
        self.assertEqual(result["gaps"], [])
        self.assertEqual(result["sources"], ["registry/fleet.json"])

    def test_report_preview_flags_missing_metrics(self) -> None:
        result = self.core.report_preview(self.fleet, data="{}")
        self.assertTrue(result["ok"])
        self.assertTrue(any("No metrics" in gap for gap in result["gaps"]))

    def test_sdk_surface_exposes_counts_without_client(self) -> None:
        result = self.core.sdk_surface(self.fleet, api="jarvis", client="python")
        self.assertTrue(result["ok"])
        self.assertEqual(result["counts"]["agents_live"], 20)
        self.assertEqual(result["counts"]["tools_ready"], 28)
        self.assertIn("/status", result["endpoints"])
        self.assertIn("fleet.list", result["mcp_methods"])

    def test_github_read_public_data_and_redaction(self) -> None:
        payload = {
            "full_name": "octocat/Hello-World",
            "stargazers_count": 100,
            "token": "should-not-leak",
        }

        class FakeResponse:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return json.dumps(payload).encode("utf-8")

            headers = {
                "X-RateLimit-Remaining": "49",
                "X-RateLimit-Limit": "50",
            }

        with patch.object(self.core.urllib.request, "urlopen", return_value=FakeResponse()):
            result = self.core.github_read(
                self.fleet,
                repo="octocat/Hello-World",
                section="repos",
            )
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["repo"], "octocat/Hello-World")
        self.assertEqual(result["data"]["full_name"], "octocat/Hello-World")
        self.assertEqual(result["data"]["token"], "<redacted>")
        self.assertEqual(result["rate_limit"]["remaining"], "49")

    def test_github_read_rejects_invalid_repo(self) -> None:
        result = self.core.github_read(self.fleet, repo="not-a-repo")
        self.assertFalse(result["ok"])
        self.assertIn("owner/name", result["error"])


if __name__ == "__main__":
    unittest.main()