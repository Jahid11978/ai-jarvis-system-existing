"""Release gate for the jahid11978 PC System.

Checks the things that should never ship broken: version/changelog agreement,
secret leaks, forbidden files in git, registry counts, MCP/web wiring and the
manual deploy gate. Read-only; exits 1 with a specific message otherwise.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parent.parent

SECRET_PATTERNS = (
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key id"),
    (re.compile(r"ghp_[A-Za-z0-9]{36}"), "GitHub personal access token"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{80,}"), "GitHub fine-grained token"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private key"),
    (re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"), "API key"),
)

FORBIDDEN_PREFIXES = (
    "node_modules/",
    "dist/",
    "__pycache__/",
    ".tmpcheck",
    ".tesseract/",
)
FORBIDDEN_EXACT = {".env", ".env.local", ".env.production"}
FORBIDDEN_SUFFIXES = (".lnk", ".pyc")


def check_version(registry: dict, changelog: str) -> list[str]:
    version = str(registry.get("version", ""))
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        return [f"registry.json version is not semver: {version!r}"]
    if f"## v{version}" not in changelog:
        return [f"CHANGELOG.md has no '## v{version}' entry"]
    return []


def check_secrets(paths: Iterable[Path]) -> list[str]:
    errors = []
    for path in paths:
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for pattern, label in SECRET_PATTERNS:
            if pattern.search(text):
                try:
                    display = path.relative_to(ROOT)
                except ValueError:
                    display = path
                errors.append(f"possible {label} in {display}")
    return errors


def check_forbidden(tracked: Iterable[str]) -> list[str]:
    errors = []
    for path in tracked:
        if (
            path in FORBIDDEN_EXACT
            or path.startswith(FORBIDDEN_PREFIXES)
            or path.endswith(FORBIDDEN_SUFFIXES)
        ):
            errors.append(f"forbidden file tracked: {path}")
    return errors


def tracked_files(root: Path = ROOT) -> list[str]:
    try:
        out = subprocess.check_output(
            ["git", "-C", str(root), "ls-files"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return []
    return out.splitlines()


def check_release(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    paths = {
        "registry.json": root / "registry.json",
        "registry/fleet.json": root / "registry" / "fleet.json",
        "registry/aom-source.json": root / "registry" / "aom-source.json",
        "registry/proposed.json": root / "registry" / "proposed.json",
        "ai-jarvis.py": root / "ai-jarvis.py",
        "scripts/build_agents.py": root / "scripts" / "build_agents.py",
        "scripts/build_skills_tools.py": root / "scripts" / "build_skills_tools.py",
        "scripts/build_catalogs.py": root / "scripts" / "build_catalogs.py",
        "scripts/build_collections.py": root / "scripts" / "build_collections.py",
        "scripts/build_proposed.py": root / "scripts" / "build_proposed.py",
        "proposed/index.json": root / "proposed" / "index.json",
        "collections/index.json": root / "collections" / "index.json",
        "assistants/index.json": root / "assistants" / "index.json",
        "workers/index.json": root / "workers" / "index.json",
        "bots/index.json": root / "bots" / "index.json",
        "agents/skills/index.json": root / "agents" / "skills" / "index.json",
        "scripts/activate_agents.py": root / "scripts" / "activate_agents.py",
        "skills-tools/index.json": root / "skills-tools" / "index.json",
        "catalogs/index.json": root / "catalogs" / "index.json",
        "DEPLOYMENT_CHECKLIST.md": root / "DEPLOYMENT_CHECKLIST.md",
        "integrations/index.json": root / "integrations" / "index.json",
        "integrations/source.json": root / "integrations" / "source.json",
        "scripts/build_integrations.py": root / "scripts" / "build_integrations.py",
        "scripts/audit_build.py": root / "scripts" / "audit_build.py",
        "BUILD_GAPS.md": root / "BUILD_GAPS.md",
        "agents/index.json": root / "agents" / "index.json",
        "jarvis/package.json": root / "jarvis" / "package.json",
        "jarvis/src/App.tsx": root / "jarvis" / "src" / "App.tsx",
        "jarvis/README.md": root / "jarvis" / "README.md",
        ".github/workflows/deploy.yml": root / ".github" / "workflows" / "deploy.yml",
        "AI-JARVIS-ALL-IN-ONE.md": root / "AI-JARVIS-ALL-IN-ONE.md",
    }
    for label, path in paths.items():
        if not path.exists():
            errors.append(f"missing: {label}")

    if errors:
        return errors

    registry = json.loads(paths["registry.json"].read_text(encoding="utf-8"))
    changelog = paths["AI-JARVIS-ALL-IN-ONE.md"].read_text(encoding="utf-8")
    errors += check_version(registry, changelog)

    errors += check_secrets(paths.values())
    errors += check_forbidden(tracked_files(root))

    fleet = json.loads(paths["registry/fleet.json"].read_text(encoding="utf-8"))
    counts = (len(fleet.get("agents", [])), len(fleet.get("skills", [])), len(fleet.get("tools", [])))
    if counts != (20, 27, 28):
        errors.append(f"fleet counts are {counts}, expected (20, 27, 28)")

    aom = json.loads(paths["registry/aom-source.json"].read_text(encoding="utf-8"))
    if aom.get("counts") != {"live_skills": 27, "live_tools": 28, "total_live_records": 55}:
        errors.append("aom-source.json counts are not 27 skills / 28 tools / 55 records")

    proposed = json.loads(paths["registry/proposed.json"].read_text(encoding="utf-8"))
    if proposed.get("total_proposed_skills") != 120 or proposed.get("categories") != 12:
        errors.append("proposed catalog must be 120 skills across 12 categories")

    mcp_text = paths["ai-jarvis.py"].read_text(encoding="utf-8")
    for tool in fleet.get("mcp", {}).get("tools", []):
        if tool not in mcp_text:
            errors.append(f"ai-jarvis.py does not expose {tool}")

    deploy = paths[".github/workflows/deploy.yml"].read_text(encoding="utf-8")
    if "workflow_dispatch" not in deploy:
        errors.append("deploy.yml is not manually triggered (workflow_dispatch missing)")

    return errors


def main() -> int:
    errors = check_release()
    if errors:
        print("RELEASE POLICY FAILED")
        for error in errors:
            print(f"  - {error}")
        return 1
    print("RELEASE POLICY: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())