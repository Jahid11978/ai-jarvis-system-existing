#!/usr/bin/env python3
"""Validate the jahid11978 fleet: registry, generated page, counts and CI.

Read-only. Exit 0 when everything agrees, 1 with a specific message otherwise.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_index import build  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FLEET = ROOT / "registry" / "fleet.json"
INDEX = ROOT / "index.html"
REGISTRY = ROOT / "registry.json"
CI = ROOT / ".github" / "workflows" / "ci.yml"
MCP = ROOT / "mcp" / "fleet_server.py"
AOM = ROOT / "registry" / "aom-source.json"
PROPOSED = ROOT / "registry" / "proposed.json"

EXPECTED = {
    "agents_total": 20,
    "agents_live": 7,
    "agents_planned": 13,
    "skills": 27,
    "tools": 28,
}
LIVE_STATES = {"working", "online", "idle"}
UNDEFINED_FIELDS = {"inputs", "outputs", "validation", "reliability", "examples", "usage_history"}


def load(path):
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def main():
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    fleet = load(FLEET)
    check(fleet.get("schema") == "jahid11978.fleet.v1", "fleet.schema is not jahid11978.fleet.v1")
    check(fleet.get("yes_gate") is True, "fleet.yes_gate must be true")

    agents = fleet.get("agents", [])
    skills = fleet.get("skills", [])
    tools = fleet.get("tools", [])
    counts = fleet.get("counts", {})

    check(len(agents) == EXPECTED["agents_total"], f"agents = {len(agents)}, expected {EXPECTED['agents_total']}")
    check(len(skills) == EXPECTED["skills"], f"skills = {len(skills)}, expected {EXPECTED['skills']}")
    check(len(tools) == EXPECTED["tools"], f"tools = {len(tools)}, expected {EXPECTED['tools']}")

    live = [a for a in agents if a.get("status") == "live"]
    planned = [a for a in agents if a.get("status") == "planned"]
    check(len(live) == EXPECTED["agents_live"], f"live agents = {len(live)}, expected {EXPECTED['agents_live']}")
    check(len(planned) == EXPECTED["agents_planned"], f"planned agents = {len(planned)}, expected {EXPECTED['agents_planned']}")
    check(len(live) + len(planned) == len(agents), "an agent has a status other than live/planned")

    ids = [a.get("id") for a in agents] + [s.get("id") for s in skills] + [t.get("id") for t in tools]
    names = [a.get("name") for a in agents] + [s.get("name") for s in skills] + [t.get("name") for t in tools]
    check(len(set(ids)) == len(ids), "duplicate ids across agents/skills/tools")
    check(len(set(names)) == len(names), "duplicate names across agents/skills/tools")

    for agent in live:
        check(agent.get("requires_yes") is False, f"agent {agent.get('id')}: live agent must not require YES")
        check(agent.get("live_status") in LIVE_STATES,
              f"agent {agent.get('id')}: bad live_status {agent.get('live_status')!r}")
    for agent in planned:
        check(agent.get("requires_yes") is True, f"agent {agent.get('id')}: planned agent must require YES")
        check(agent.get("live_status") in (None, ""), f"agent {agent.get('id')}: planned agent has a live status")

    for collection, label in ((skills, "skill"), (tools, "tool")):
        for item in collection:
            check(item.get("status") == "ready", f"{label} {item.get('id')}: status is not ready")
            missing = UNDEFINED_FIELDS - set(item.get("fields_undefined") or [])
            check(not missing, f"{label} {item.get('id')}: fields_undefined missing {sorted(missing)}")

    check(counts.get("agents_listed") == len(agents), "counts.agents_listed does not match the agents array")
    check(counts.get("agents_live") == len(live), "counts.agents_live does not match the agents array")
    check(counts.get("agents_planned") == len(planned), "counts.agents_planned does not match the agents array")
    check(counts.get("skills_live") == len(skills), "counts.skills_live does not match the skills array")
    check(counts.get("tools_ready") == len(tools), "counts.tools_ready does not match the tools array")

    # The page must be the generated artifact, not a hand-edited copy.
    check(INDEX.exists(), "index.html is missing")
    if INDEX.exists():
        check(INDEX.read_text(encoding="utf-8") == build(fleet),
              "index.html is stale: run scripts/build_index.py and commit the result")

    check(REGISTRY.exists(), "registry.json is missing")
    if REGISTRY.exists():
        reg = load(REGISTRY)
        check(reg.get("fleet_file") == "registry/fleet.json", "registry.json.fleet_file must be registry/fleet.json")
        reg_agents = reg.get("agents", {})
        check(reg_agents.get("listed") == len(agents), "registry.json agents.listed is stale")
        check(reg_agents.get("live") == len(live), "registry.json agents.live is stale")
        check(reg_agents.get("planned") == len(planned), "registry.json agents.planned is stale")
        check(reg.get("skills_live") == len(skills), "registry.json skills_live is stale")
        check(reg.get("tools_ready") == len(tools), "registry.json tools_ready is stale")

    check(CI.exists(), ".github/workflows/ci.yml is missing")
    if CI.exists():
        ci_text = CI.read_text(encoding="utf-8")
        check("scripts/validate_fleet.py" in ci_text, "CI does not run scripts/validate_fleet.py")
        check("scripts/smoke_mcp.py" in ci_text, "CI does not run scripts/smoke_mcp.py")
        check("scripts/release_policy.py" in ci_text, "CI does not run scripts/release_policy.py")
        check("unittest" in ci_text, "CI does not run the unit tests")
        check("deploy" in ci_text.lower(), "CI has no deploy guard note")
        check("devdesktop:build" in ci_text, "CI does not build DevDesktop")
        check("smoke:devtools" in ci_text, "CI does not smoke DevDesktop")

    check(MCP.exists(), "mcp/fleet_server.py is missing")
    if MCP.exists():
        mcp_text = MCP.read_text(encoding="utf-8")
        for tool in fleet.get("mcp", {}).get("tools", []):
            check(tool in mcp_text, f"mcp/fleet_server.py does not expose {tool}")

    check(AOM.exists(), "registry/aom-source.json is missing (the 55-record source registry)")
    if AOM.exists():
        aom = load(AOM)
        check(
            aom.get("counts") == {"live_skills": 27, "live_tools": 28, "total_live_records": 55},
            "aom counts are not 27 skills / 28 tools / 55 records",
        )
        records = aom.get("records", [])
        check(len(records) == 55, f"aom records = {len(records)}, expected 55")
        aom_skills = {r.get("id") for r in records if r.get("kind") == "skill"}
        aom_tools = {r.get("id") for r in records if r.get("kind") == "tool"}
        check(aom_skills == {s.get("id") for s in skills}, "aom skills do not match registry/fleet.json skills")
        check(aom_tools == {t.get("id") for t in tools}, "aom tools do not match registry/fleet.json tools")
        catalog = aom.get("proposed_catalog", {})
        check(catalog.get("total_proposed_skills") == 120, "aom proposed catalog is not 120 skills")
        check(catalog.get("categories") == 12, "aom proposed catalog is not 12 categories")
        check("not live" in str(catalog.get("status", "")).lower(), "aom proposed catalog must be marked not live")

    check(PROPOSED.exists(), "registry/proposed.json is missing")
    if PROPOSED.exists():
        proposed = load(PROPOSED)
        check(proposed.get("total_proposed_skills") == 120, "proposed.json must list 120 proposed skills")
        check(proposed.get("categories") == 12, "proposed.json must list 12 categories")
        check("not live" in str(proposed.get("status", "")).lower(), "proposed.json must be marked not live")

    for required in (
        "scripts/release_policy.py",
        "scripts/smoke_mcp.py",
        "DEPLOYMENT_CHECKLIST.md",
        ".github/workflows/deploy.yml",
        "system/cli.py",
        "system/engine.py",
        "SYSTEM.md",
    ):
        check((ROOT / required).exists(), f"{required} is missing")

    web_dir = ROOT / "web"
    check((ROOT / "scripts" / "sync_fleet.mjs").exists(), "scripts/sync_fleet.mjs is missing")
    if (web_dir / "package.json").exists():
        web_pkg = json.loads((web_dir / "package.json").read_text(encoding="utf-8"))
        build_script = web_pkg.get("scripts", {}).get("build", "")
        check("build" in web_pkg.get("scripts", {}), "web/package.json has no build script")
        check("vite build" in build_script, "web build does not run vite build")
        check((web_dir / "tsconfig.json").exists(), "web/tsconfig.json is missing")
        check((web_dir / ".gitignore").exists(), "web/.gitignore is missing")
        synced = web_dir / "src" / "fleet.json"
        check(synced.exists(), "web/src/fleet.json is missing (run scripts/sync_fleet.mjs or npm run build)")
        if synced.exists():
            check(
                synced.read_text(encoding="utf-8") == FLEET.read_text(encoding="utf-8"),
                "web/src/fleet.json is stale (run scripts/sync_fleet.py)",
            )
    else:
        errors.append("web/ (frontend) is missing")

    if errors:
        print("FAIL")
        for error in errors:
            print(f"  - {error}")
        return 1

    print(
        "PASS: "
        f"{len(agents)} agents ({len(live)} live / {len(planned)} planned), "
        f"{len(skills)} skills, {len(tools)} tools, "
        "index.html is current, registry.json and CI agree"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())