import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import importlib.util

_spec = importlib.util.spec_from_file_location(
    "ai_jarvis_core", Path(__file__).resolve().parents[1] / "ai-jarvis.py"
)
_core = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _core
_spec.loader.exec_module(_core)
audit = _core.audit
engine = _core.engine
executors = _core.executors
planner = _core.planner
load_fleet = _core.load_fleet
Handler = _core.Handler

FLEET = load_fleet()


class PlannerTests(unittest.TestCase):
    def test_backend_plan_is_read_only(self):
        plan = planner.build_plan(FLEET, "check backend status")
        self.assertEqual(plan["risk"], "read")
        self.assertFalse(plan["requires_yes"])
        self.assertEqual(len(plan["steps"]), 3)
        self.assertEqual(plan["steps"][1]["tool"], "TL-24")
        self.assertEqual(plan["steps"][1]["executor"], "backend.status")

    def test_deploy_plan_is_consequential(self):
        plan = planner.build_plan(FLEET, "deploy the app")
        self.assertEqual(plan["risk"], "consequential")
        self.assertTrue(plan["requires_yes"])
        self.assertEqual(plan["steps"][1]["action"], "consequential")

    def test_registry_plan_uses_local_executor(self):
        plan = planner.build_plan(FLEET, "check registry")
        self.assertEqual(plan["steps"][1]["executor"], "registry.counts")


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.audit = Path(self.tmp.name) / "audit.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def test_dry_run_does_not_execute(self):
        plan = planner.build_plan(FLEET, "check registry")
        results, status = engine.execute_plan(
            FLEET, plan, execute=False, audit_path=self.audit
        )
        self.assertEqual(status, "dry_run")
        self.assertTrue(all(result.status == "planned" for result in results))
        entry = json.loads(self.audit.read_text(encoding="utf-8").strip().splitlines()[-1])
        self.assertEqual(entry["event"]["mode"], "dry_run")

    def test_execute_read_only_registry(self):
        plan = planner.build_plan(FLEET, "check registry")
        results, status = engine.execute_plan(
            FLEET, plan, execute=True, audit_path=self.audit
        )
        self.assertEqual(status, "executed")
        self.assertTrue(all(result.status == "executed" for result in results))

    def test_consequential_needs_yes(self):
        plan = planner.build_plan(FLEET, "deploy the app")
        results, status = engine.execute_plan(
            FLEET, plan, execute=True, approve=False, audit_path=self.audit
        )
        self.assertEqual(status, "needs_yes")
        self.assertEqual(results[1].status, "requires_yes")

    def test_execute_plan_rejects_non_boolean_flags(self):
        plan = planner.build_plan(FLEET, "deploy the app")
        plan["steps"][1]["executor"] = "fake.write"
        calls = []

        def fake_write(fleet, audit_path=None, **kwargs):
            calls.append(True)
            return {"ok": True}

        executors.EXECUTORS["fake.write"] = fake_write
        try:
            for execute, approve in [
                (True, "false"),
                (True, 1),
                (True, {}),
                ("false", False),
                (1, False),
                ({}, False),
            ]:
                with self.subTest(execute=execute, approve=approve):
                    with self.assertRaises(ValueError):
                        engine.execute_plan(
                            FLEET, plan, execute=execute, approve=approve
                        )
                    self.assertEqual(calls, [])
        finally:
            executors.EXECUTORS.pop("fake.write", None)

    def test_consequential_with_yes_still_blocked(self):
        plan = planner.build_plan(FLEET, "deploy the app")
        results, status = engine.execute_plan(
            FLEET, plan, execute=True, approve=True, audit_path=self.audit
        )
        self.assertEqual(status, "blocked")
        self.assertEqual(results[1].status, "blocked")
        self.assertIn("no executor", results[1].detail)

    def test_audit_hash_chain(self):
        audit.append({"event": "one"}, self.audit)
        audit.append({"event": "two"}, self.audit)
        ok, message = audit.verify(self.audit)
        self.assertTrue(ok, message)


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def _post(self, path, payload):
        request = urllib.request.Request(
            f"{self.base}{path}",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as exc:
            try:
                return exc.code, json.loads(exc.read())
            finally:
                exc.close()

    def test_status_and_plan(self):
        with urllib.request.urlopen(f"{self.base}/status", timeout=5) as response:
            status = json.loads(response.read())
        self.assertEqual(status["skills"], 27)
        code, plan = self._post("/plan", {"goal": "check backend status"})
        self.assertEqual(code, 200)
        self.assertEqual(plan["risk"], "read")

    def test_run_is_gated(self):
        code, body = self._post("/run", {"goal": "deploy the app", "execute": True})
        self.assertEqual(code, 403)
        self.assertEqual(body["run_status"], "needs_yes")

    def test_run_rejects_non_boolean_flags(self):
        cases = [
            {"goal": "deploy the app", "execute": "false", "yes": "false"},
            {"goal": "deploy the app", "execute": True, "yes": "false"},
            {"goal": "deploy the app", "execute": "false", "yes": True},
            {"goal": "deploy the app", "execute": 1, "yes": False},
            {"goal": "deploy the app", "execute": False, "yes": 1},
            {"goal": "deploy the app", "execute": False, "yes": {}},
        ]
        for payload in cases:
            with self.subTest(payload=payload):
                code, body = self._post("/run", payload)
                self.assertEqual(code, 400)
                self.assertNotIn("run_status", body)
                self.assertNotIn("results", body)


if __name__ == "__main__":
    unittest.main()