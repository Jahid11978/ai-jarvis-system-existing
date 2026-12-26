# Agents — jahid11978

Single source of truth: [`registry/fleet.json`](../registry/fleet.json)

20 agents · 7 live · 13 planned · 27 skills · 28 tools

- Live: Core, Research, Code, Monitor, Voice, Security, Memory
- Planned: Muse Agent 01–13, activation only after an explicit Jahid YES
- Skills and tools carry over from the AOM registry (55 records, all `ready`)

MCP: the `jahid-fleet` server (`mcp/fleet_server.py`) exposes `fleet.list`, `fleet.get`, `backend.status`, `registry.search`, `activity.log`, `audit.verify` and `plan.preview`. All seven are read-only.

Validation: `python scripts/validate_fleet.py` — counts, ids, YES invariants, generated page drift, registry and CI agreement.

Build: `index.html` is generated from `registry/fleet.json` by `scripts/build_index.py`; edit the registry, never the page.

Build by Jahid. Email hidden. Free, no payment.