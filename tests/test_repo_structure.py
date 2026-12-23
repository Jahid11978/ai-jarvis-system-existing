import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class RepoStructureTests(unittest.TestCase):
    def test_required_files_exist(self):
        required = [
            "registry/fleet.json",
            "registry/aom-source.json",
            "registry/proposed.json",
            "registry.json",
            "mcp/fleet_server.py",
            "mcp/README.md",
            "scripts/validate_fleet.py",
            "scripts/smoke_mcp.py",
            "scripts/release_policy.py",
            "DEPLOYMENT_CHECKLIST.md",
            "index.html",
            "web/package.json",
            "web/src/App.tsx",
            ".github/workflows/ci.yml",
            ".github/workflows/deploy.yml",
            "system/cli.py",
            "system/engine.py",
            "SYSTEM.md",
            "STRUCTURE.md",
        ]
        missing = [name for name in required if not (ROOT / name).exists()]
        self.assertEqual(missing, [])

    def test_counts_and_source_match(self):
        fleet = json.loads((ROOT / "registry/fleet.json").read_text(encoding="utf-8"))
        self.assertEqual(
            (len(fleet["agents"]), len(fleet["skills"]), len(fleet["tools"])),
            (20, 27, 28),
        )
        aom = json.loads((ROOT / "registry/aom-source.json").read_text(encoding="utf-8"))
        self.assertEqual(
            aom["counts"],
            {"live_skills": 27, "live_tools": 28, "total_live_records": 55},
        )
        self.assertEqual(len(aom["records"]), 55)

    def test_no_junk_tracked(self):
        tracked = subprocess.check_output(
            ["git", "-C", str(ROOT), "ls-files"], text=True
        ).splitlines()
        bad = [
            path
            for path in tracked
            if path.endswith((".lnk", ".pyc"))
            or path.startswith(
                ("node_modules/", "dist/", "__pycache__/", ".tmpcheck", ".tesseract/")
            )
        ]
        self.assertEqual(bad, [])

    def test_ci_runs_new_checks(self):
        ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        for needle in (
            "scripts/validate_fleet.py",
            "scripts/smoke_mcp.py",
            "scripts/release_policy.py",
            "unittest",
        ):
            self.assertIn(needle, ci)

    def test_deploy_is_manual(self):
        deploy = (ROOT / ".github/workflows/deploy.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch", deploy)
        self.assertNotIn("push:", deploy)


if __name__ == "__main__":
    unittest.main()