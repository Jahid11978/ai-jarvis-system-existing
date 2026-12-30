"""Agent registry/spec tests: counts, read-only bindings, and generated artifacts."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_agents  # noqa: E402


class AgentSpecTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.fleet = json.loads((ROOT / "registry" / "fleet.json").read_text(encoding="utf-8"))
        cls.agents = cls.fleet["agents"]
        cls.tools = {tool["id"]: tool for tool in cls.fleet["tools"]}

    def test_counts(self) -> None:
        live = [agent for agent in self.agents if agent["status"] == "live"]
        planned = [agent for agent in self.agents if agent["status"] == "planned"]
        self.assertEqual(len(self.agents), 20)
        self.assertEqual(len(live), 20)
        self.assertEqual(len(planned), 0)
        self.assertEqual(len(live) + len(planned), len(self.agents))

    def test_every_agent_has_a_complete_spec(self) -> None:
        for agent in self.agents:
            with self.subTest(agent=agent["id"]):
                for field in build_agents.TEXT_FIELDS:
                    self.assertIsInstance(agent.get(field), str)
                    self.assertTrue(agent[field].strip(), f"{agent['id']}: {field} is empty")
                for field in build_agents.LIST_FIELDS:
                    self.assertIsInstance(agent.get(field), list)
                    self.assertTrue(agent[field], f"{agent['id']}: {field} is empty")

    def test_tools_are_read_only(self) -> None:
        for agent in self.agents:
            for tool_id in agent["tools"]:
                with self.subTest(agent=agent["id"], tool=tool_id):
                    self.assertIn(tool_id, build_agents.READ_ONLY_TOOLS)
                    self.assertIn(tool_id, self.tools)
                    self.assertTrue(self.tools[tool_id].get("read_only"))

    def test_permissions_are_read_only(self) -> None:
        for agent in self.agents:
            for permission in agent["permissions"]:
                with self.subTest(agent=agent["id"], permission=permission):
                    self.assertIn(permission, build_agents.READ_ONLY_PERMISSIONS)

    def test_live_and_planned_gate(self) -> None:
        for agent in self.agents:
            if agent["status"] == "live":
                self.assertIs(agent["requires_yes"], False, agent["id"])
                self.assertIn(agent.get("live_status"), {"working", "online", "idle"})
            else:
                self.assertIs(agent["requires_yes"], True, agent["id"])
                self.assertNotIn("live_status", agent)

    def test_generated_specs_are_current(self) -> None:
        self.assertEqual(build_agents.check(self.fleet), [])

    def test_index_covers_every_agent(self) -> None:
        index = json.loads((ROOT / "agents" / "index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["counts"]["agents"], 20)
        self.assertEqual(index["counts"]["live"], 20)
        self.assertEqual(index["counts"]["planned"], 0)
        self.assertEqual([item["id"] for item in index["agents"]], [agent["id"] for agent in self.agents])


if __name__ == "__main__":
    unittest.main()