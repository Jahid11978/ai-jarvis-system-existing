#!/usr/bin/env python3
"""Read-only build/readiness audit for jahid11978.

Checks the local build (registry, agent specs, generated index, JARVIS sources)
and reports what still needs source data, credentials, or owner approval. Exit 0
for a normal report; `--strict` exits 1 only on a local build failure.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_agents  # noqa: E402
import build_index  # noqa: E402
import build_skills_tools  # noqa: E402
import build_catalogs  # noqa: E402
import build_collections  # noqa: E402
import build_proposed  # noqa: E402
import build_integrations  # noqa: E402

FLEET = ROOT / "registry" / "fleet.json"
PROPOSED = ROOT / "registry" / "proposed.json"
INDEX = ROOT / "index.html"
JARVIS = ROOT / "jarvis"
JARVIS_FILES = (
    "package.json",
    "package-lock.json",
    "vite.config.ts",
    "tsconfig.json",
    "index.html",
    "README.md",
    "src/main.tsx",
    "src/App.tsx",
)


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str]) -> int:
    try:
        fleet = load(FLEET)
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"BUILD AUDIT: FAIL\n  - {exc}")
        return 1

    local_failures: list[str] = []

    def report(label: str, detail: str, ok: bool) -> None:
        print(f"  [{'OK' if ok else 'FAIL'}] {label}: {detail}")
        if not ok:
            local_failures.append(label)

    print("BUILD AUDIT")
    print("== LOCAL BUILD ==")

    agents = fleet.get("agents", [])
    skills = fleet.get("skills", [])
    tools = fleet.get("tools", [])
    counts = fleet.get("counts", {})
    expected = (20, 20, 0, 27, 28)
    actual = (
        len(agents),
        sum(1 for a in agents if a.get("status") == "live"),
        sum(1 for a in agents if a.get("status") == "planned"),
        len(skills),
        len(tools),
    )
    report("fleet counts", f"{actual[0]} agents ({actual[1]} live / {actual[2]} planned), {actual[3]} skills, {actual[4]} tools", actual == expected)

    spec_errors = build_agents.check(fleet)
    report("agent specs", f"{len(agents)} generated specs ({actual[1]} live / {actual[2]} planned)", not spec_errors)
    for error in spec_errors:
        print(f"    - {error}")

    catalog_errors = build_catalogs.check(fleet)
    catalog_total = sum(
        int(fleet.get("unitemized_catalogs", {}).get(key, 0))
        for key, _prefix, _folder in build_catalogs.KINDS
    )
    report(
        "catalog slots",
        f"{catalog_total}/{catalog_total} cataloged, 0 live",
        not catalog_errors,
    )
    for error in catalog_errors[:10]:
        print(f"    - {error}")

    collection_errors = build_collections.check(fleet)
    report(
        "collections",
        f"{len(fleet.get('skills', []))}/27 skills across 4 categories",
        not collection_errors,
    )
    for error in collection_errors[:10]:
        print(f"    - {error}")

    proposed_errors = build_proposed.check(load(PROPOSED))
    proposed_source = load(PROPOSED)
    report(
        "proposed catalog",
        f"{proposed_source.get('total_proposed_skills', 0)}/{proposed_source.get('total_proposed_skills', 0)} proposed, 0 live",
        not proposed_errors,
    )
    for error in proposed_errors[:10]:
        print(f"    - {error}")

    integration_errors = build_integrations.check(fleet)
    integration_index = json.loads((ROOT / "integrations" / "index.json").read_text(encoding="utf-8"))
    integration_counts = integration_index.get("counts", {})
    report(
        "integration gates",
        f"{integration_counts.get('gated', 0)} gated "
        f"({integration_counts.get('needs_credentials', 0)} credentials, "
        f"{integration_counts.get('needs_approval', 0)} approval, "
        f"{integration_counts.get('blocked_no_executor', 0)} blocked)",
        not integration_errors,
    )
    for error in integration_errors[:10]:
        print(f"    - {error}")

    try:
        index_current = INDEX.read_text(encoding="utf-8") == build_index.build(fleet)
    except (OSError, KeyError, TypeError) as exc:
        index_current = False
        print(f"    - index check error: {exc}")
    report("index.html", "current" if index_current else "stale (run npm run build)", index_current)

    missing_jarvis = [name for name in JARVIS_FILES if not (JARVIS / name).exists()]
    report(
        "jarvis sources",
        "present" if not missing_jarvis else "missing: " + ", ".join(missing_jarvis),
        not missing_jarvis,
    )
    built = (JARVIS / "dist" / "index.html").exists()
    print(f"  [{'OK' if built else 'GAP'}] jarvis dist: {'built' if built else 'not built (run npm run jarvis:build)'}")

    wired = [t for t in tools if t.get("executor") or t.get("read_only")]
    unwired = len(tools) - len(wired)
    unsafe_wired = [t.get("id") for t in wired if not t.get("read_only")]
    report(
        "tool wiring",
        f"{len(wired)}/{len(tools)} tools wired (all read-only)" if not unsafe_wired else f"unsafe wired tools: {unsafe_wired}",
        not unsafe_wired,
    )

    spec_errors = build_skills_tools.check(fleet)
    report(
        "skills/tools specs",
        f"{len(skills) + len(tools)}/55 specs generated, {len(wired)} wired tools",
        not spec_errors,
    )
    for error in spec_errors:
        print(f"    - {error}")

    undefined_skills = sum(1 for s in skills if s.get("fields_undefined"))
    undefined_tools = sum(1 for t in tools if t.get("fields_undefined"))
    print("== GAPS / NEEDS SOURCE ==")
    print(f"  skill/tool spec fields undefined: {undefined_skills}/{len(skills)} skills, {undefined_tools}/{len(tools)} tools")
    print(f"  unwired tools: {unwired}/{len(tools)} (external integrations/credentials/approval)")
    catalogs = fleet.get("unitemized_catalogs", {})
    print(
        "  unitemized catalogs: "
        f"{catalogs.get('capabilities', '?')} capabilities, "
        f"{catalogs.get('protocols', '?')} protocols, "
        f"{catalogs.get('system_parts', '?')} system parts"
    )
    print(f"  proposed skills (not live): {counts.get('skills_proposed', '?')}")
    planned_now = counts.get("agents_planned", "?")
    listed_now = counts.get("agents_listed", "?")
    print(f"  planned agents: {planned_now}/{listed_now}" + (" (all live)" if planned_now == 0 else " (need explicit YES)"))

    print("== EXTERNAL / APPROVAL ==")
    print("  deploy: target/environment/rollback + owner YES; no deploy command bundled")
    print("  GitHub/Supabase/Vercel: auth/token/project/ownership; not guessed")
    print("  real model/tool execution: provider credentials + policy; not bundled")
    print("  PC autorun/stop/change: owner YES; report-only by default")

    if "--strict" in argv[1:] and local_failures:
        print("\nAUDIT: FAIL (local build)")
        for item in local_failures:
            print(f"  - {item}")
        return 1

    print("\nAUDIT: local build checked; gaps are reported, not silently closed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))