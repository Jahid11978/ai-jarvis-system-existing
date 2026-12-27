# Agents — jahid11978

Single source of truth: [`registry/fleet.json`](../registry/fleet.json)

20 agents · 7 live · 13 planned · 27 skills · 28 tools

- Live: Core, Research, Code, Monitor, Voice, Security, Memory
- Planned: Muse Agent 01–13, with built specs; activation only after an explicit
  Jahid YES
- Skills and tools carry over from the AOM registry (55 records, all `ready`)

Agent specs are generated into `agents/<id>.json` and `agents/index.json` by
`python scripts/build_agents.py`. The registry is the source of truth; run
`python scripts/build_agents.py --check` to verify the committed build.

Separate standalone UI: [`jarvis/`](../jarvis/) is the JARVIS ULTIMATE v4.0
12-agent React dashboard (mock data; not the core fleet). It is an additional
interface, not a replacement for `registry/fleet.json`.

MCP: the `jahid-fleet` server is `ai-jarvis.py mcp` (read-only JSON-RPC; smoke
17/17). It exposes `fleet.list`, `fleet.get`, `backend.status`,
`registry.search`, `activity.log`, `audit.verify`, and `plan.preview`.

Validation: `python scripts/validate_fleet.py` — counts, ids, YES invariants,
agent specs, generated page drift, registry and CI agreement.

Skill/tool specs: 55/55 generated (0/0 undefined); 5/28 tools wired/read-only,
23 unwired; see `skills-tools/index.json`.

Build status/gaps: `npm run audit` (read-only) and `BUILD_GAPS.md`.

Build: `index.html` is generated from `registry/fleet.json` by
`scripts/build_index.py`; edit the registry, never the page.

Build by Jahid. Email hidden. Free, no payment.
