import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.release_policy import check_forbidden, check_secrets, check_version


class CheckVersionTests(unittest.TestCase):
    def test_matching_version_passes(self):
        self.assertEqual(
            check_version({"version": "1.2.3"}, "# Changelog\n\n## v1.2.3 — today\n"),
            [],
        )

    def test_missing_version_entry_fails(self):
        errors = check_version({"version": "1.2.3"}, "# Changelog\n\n## v1.2.2 — old\n")
        self.assertTrue(errors)
        self.assertIn("v1.2.3", errors[0])

    def test_non_semver_fails(self):
        errors = check_version({"version": "latest"}, "# Changelog\n\n## vlatest\n")
        self.assertTrue(errors)


class CheckSecretsTests(unittest.TestCase):
    def test_clean_text_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "clean.txt"
            path.write_text("nothing secret here\n", encoding="utf-8")
            self.assertEqual(check_secrets([path]), [])

    def test_token_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.txt"
            path.write_text("token ghp_" + "a" * 36 + "\n", encoding="utf-8")
            errors = check_secrets([path])
            self.assertTrue(errors)
            self.assertIn("GitHub personal access token", errors[0])


class CheckForbiddenTests(unittest.TestCase):
    def test_junk_is_flagged(self):
        errors = check_forbidden(
            ["node_modules/pkg/index.js", "dist/app.js", "x.lnk", "__pycache__/a.pyc"]
        )
        self.assertEqual(len(errors), 4)

    def test_normal_files_pass(self):
        self.assertEqual(
            check_forbidden(["README.md", "registry/fleet.json", "web/src/App.tsx"]),
            [],
        )