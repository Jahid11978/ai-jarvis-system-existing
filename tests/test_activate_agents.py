"""Activation tests: explicit YES, all/specific scope, read-only enforcement."""

from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import activate_agents  # noqa: E402


class ActivationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # The committed fleet is now 20 live / 0 planned; test the pre-activation state.
        fleet = json.loads((ROOT / "registry" / "fleet.json").read_text(encoding="utf-8"))
        for agent in fleet["agents"]:
            if agent["id"].startswith("muse-"):
                agent["status"] = "planned"
                agent["live_status"] = None
                agent["requires_yes"] = True
                agent.pop("activated_at", None)
        fleet["counts"]["agents_live"] = 7
        fleet["counts"]["agents_planned"] = 13
        cls.fleet = fleet

    def _planned_ids(self, fleet: dict) -> list[str]:
        return [agent["id"] for agent in fleet["agents"] if agent["status"] == "planned"]

    def test_all_agents_can_activate(self) -> None:
        updated, activated = activate_agents.activate(
            copy.deepcopy(self.fleet),
            all=True,
            approved=True,
            live_status="online",
            activated_at="2026-12-26T00:00:00Z",
        )
        self.assertEqual(activated, self._planned_ids(self.fleet))
        self.assertEqual(sum(a["status"] == "live" for a in updated["agents"]), 20)
        self.assertEqual(sum(a["status"] == "planned" for a in updated["agents"]), 0)
        for agent in updated["agents"]:
            self.assertIs(agent["requires_yes"], False, agent["id"])
            self.assertIn(agent["live_status"], {"working", "online", "idle"}, agent["id"])
        for agent_id in self._planned_ids(self.fleet):
            agent = next(a for a in updated["agents"] if a["id"] == agent_id)
            self.assertEqual(agent["live_status"], "online", agent_id)
            self.assertIn("activated_at", agent)
        self.assertEqual(updated["counts"]["agents_live"], 20)
        self.assertEqual(updated["counts"]["agents_planned"], 0)

    def test_specific_agents_activate_only_them(self) -> None:
        updated, activated = activate_agents.activate(
            copy.deepcopy(self.fleet),
            ids=["muse-01"],
            approved=True,
            live_status="idle",
            activated_at="2026-12-26T00:00:00Z",
        )
        self.assertEqual(activated, ["muse-01"])
        muse = next(a for a in updated["agents"] if a["id"] == "muse-01")
        self.assertEqual(muse["status"], "live")
        self.assertEqual(muse["live_status"], "idle")
        self.assertIs(muse["requires_yes"], False)
        self.assertEqual(sum(a["status"] == "live" for a in updated["agents"]), 8)
        self.assertEqual(sum(a["status"] == "planned" for a in updated["agents"]), 12)

    def test_explicit_yes_is_required(self) -> None:
        with self.assertRaises(activate_agents.ActivationError):
            activate_agents.activate(copy.deepcopy(self.fleet), all=True, approved=False)

    def test_non_readonly_agent_is_blocked(self) -> None:
        fleet = copy.deepcopy(self.fleet)
        muse = next(a for a in fleet["agents"] if a["id"] == "muse-01")
        muse["permissions"].append("write")
        with self.assertRaises(activate_agents.ActivationError):
            activate_agents.activate(fleet, all=True, approved=True)

    def test_unknown_or_live_id_is_blocked(self) -> None:
        with self.assertRaises(activate_agents.ActivationError):
            activate_agents.activate(copy.deepcopy(self.fleet), ids=["nope"], approved=True)
        live_fleet = copy.deepcopy(self.fleet)
        live_fleet["agents"][0]["status"] = "live"
        with self.assertRaises(activate_agents.ActivationError):
            activate_agents.activate(live_fleet, ids=["core"], approved=True)


if __name__ == "__main__":
    unittest.main()