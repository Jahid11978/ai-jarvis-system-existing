import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import importlib.util

_spec = importlib.util.spec_from_file_location("ai_jarvis_core", ROOT / "ai-jarvis.py")
_core = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _core
_spec.loader.exec_module(_core)
audit = _core.audit
engine = _core.engine
executors = _core.executors
planner = _core.planner
load_fleet = _core.load_fleet

FLEET = load_fleet()


class ExecutorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.audit_path = Path(self.tmp.name) / "audit.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def test_registry_search_finds_file_reader(self):
        payload = executors.registry_search(
            FLEET, query="file reader", collection="tools"
        )
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["collection"], "tools")
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["results"][0]["id"], "TL-11")

    def test_registry_search_finds_skill(self):
        payload = executors.registry_search(
            FLEET, query="github", collection="skills"
        )
        self.assertTrue(payload["ok"])
        self.assertGreaterEqual(payload["count"], 1)
        self.assertIn("SK-", payload["results"][0]["id"])

    def test_registry_search_invalid_collection(self):
        payload = executors.registry_search(
            FLEET, query="anything", collection="bogus"
        )
        self.assertFalse(payload["ok"])
        self.assertIn("collection", payload["error"])

    def test_registry_search_respects_limit(self):
        payload = executors.registry_search(
            FLEET, query="", collection="tools", limit=3
        )
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["count"], 3)
        self.assertEqual(len(payload["results"]), 3)

    def test_activity_log_reads_entries_and_verifies(self):
        audit.append({"mode": "execute", "status": "executed", "goal": "one"}, self.audit_path)
        audit.append({"mode": "execute", "status": "executed", "goal": "two"}, self.audit_path)
        payload = executors.activity_log(
            FLEET, audit_path=self.audit_path, limit=10
        )
        self.assertTrue(payload["ok"])
        self.assertTrue(payload["verified"])
        self.assertEqual(payload["count"], 2)
        self.assertEqual(len(payload["entries"]), 2)
        self.assertEqual(payload["entries"][-1]["event"]["goal"], "two")

    def test_activity_log_missing_fails_closed(self):
        payload = executors.activity_log(FLEET, audit_path=self.audit_path)
        self.assertFalse(payload["ok"])
        self.assertFalse(payload["verified"])
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["entries"], [])

    def test_audit_verify_valid(self):
        audit.append({"mode": "execute", "status": "executed", "goal": "one"}, self.audit_path)
        payload = executors.audit_verify(FLEET, audit_path=self.audit_path)
        self.assertTrue(payload["ok"])
        self.assertIn("ok (", payload["message"])

    def test_audit_verify_invalid(self):
        self.audit_path.write_text("{not json}\n", encoding="utf-8")
        payload = executors.audit_verify(FLEET, audit_path=self.audit_path)
        self.assertFalse(payload["ok"])
        self.assertIn("not valid JSON", payload["message"])

    def test_plan_preview_builds_plan(self):
        payload = executors.plan_preview(FLEET, goal="check registry")
        self.assertTrue(payload["ok"])
        self.assertEqual(len(payload["plan"]["steps"]), 3)
        self.assertEqual(payload["plan"]["steps"][1]["executor"], "registry.counts")

    def test_plan_preview_requires_goal(self):
        payload = executors.plan_preview(FLEET, goal="   ")
        self.assertFalse(payload["ok"])
        self.assertIn("goal", payload["error"])


class PlannerToolTests(unittest.TestCase):
    def step2(self, goal):
        return planner.build_plan(FLEET, goal)["steps"][1]

    def test_activity_log_plan(self):
        step = self.step2("show activity log")
        self.assertEqual(step["tool"], "TL-04")
        self.assertEqual(step["executor"], "activity_log")
        self.assertEqual(step["input"], {"limit": 20})
        self.assertEqual(step["action"], "read")
        self.assertEqual(planner.build_plan(FLEET, "show activity log")["risk"], "read")

    def test_tool_search_plan(self):
        step = self.step2("search tools for file reader")
        self.assertEqual(step["tool"], "TL-06")
        self.assertEqual(step["executor"], "registry_search")
        self.assertEqual(
            step["input"],
            {"query": "file reader", "collection": "tools", "limit": 20},
        )

    def test_skill_search_plan(self):
        step = self.step2("search skills for github")
        self.assertEqual(step["tool"], "TL-05")
        self.assertEqual(step["executor"], "registry_search")
        self.assertEqual(step["input"]["collection"], "skills")
        self.assertEqual(step["input"]["query"], "github")

    def test_audit_verify_plan(self):
        step = self.step2("verify audit")
        self.assertEqual(step["tool"], "TL-04")
        self.assertEqual(step["executor"], "audit_verify")
        self.assertEqual(step["input"], {})

    def test_plan_preview_plan(self):
        step = self.step2("preview plan for check registry")
        self.assertEqual(step["tool"], "TL-26")
        self.assertEqual(step["executor"], "plan_preview")
        self.assertEqual(step["input"], {"goal": "check registry"})

    def test_consequential_read_only_tool_is_blocked(self):
        plan = planner.build_plan(FLEET, "delete the activity log")
        self.assertEqual(plan["risk"], "consequential")
        self.assertEqual(plan["steps"][1]["action"], "consequential")
        self.assertEqual(plan["steps"][1]["executor"], "activity_log")
        with tempfile.TemporaryDirectory() as tmp:
            results, status = engine.execute_plan(
                FLEET,
                plan,
                execute=True,
                approve=True,
                audit_path=Path(tmp) / "audit.jsonl",
            )
        self.assertEqual(status, "blocked")
        self.assertEqual(results[1].status, "blocked")
        self.assertIn("read-only executor", results[1].detail)


class EngineToolTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.audit_path = Path(self.tmp.name) / "audit.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def run_goal(self, goal):
        plan = planner.build_plan(FLEET, goal)
        return engine.execute_plan(
            FLEET, plan, execute=True, audit_path=self.audit_path
        )

    def test_activity_log_plan_executes(self):
        results, status = self.run_goal("show activity log")
        self.assertEqual(status, "executed")
        self.assertEqual(results[1].status, "executed")
        self.assertIn('"entries"', results[1].detail)
        self.assertTrue(audit.verify(self.audit_path)[0])

    def test_tool_search_plan_executes(self):
        results, status = self.run_goal("search tools for file reader")
        self.assertEqual(status, "executed")
        self.assertIn("registry_search", results[1].detail)
        self.assertIn("TL-11", results[1].detail)

    def test_audit_verify_plan_executes(self):
        results, status = self.run_goal("verify audit")
        self.assertEqual(status, "executed")
        self.assertIn("audit_verify", results[1].detail)
        self.assertIn('"ok": true', results[1].detail)

    def test_plan_preview_plan_executes(self):
        results, status = self.run_goal("preview plan for check registry")
        self.assertEqual(status, "executed")
        self.assertIn("plan_preview", results[1].detail)
        self.assertIn("check registry", results[1].detail)


if __name__ == "__main__":
    unittest.main()