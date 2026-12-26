# jahid11978 PC System v3 — All In One

Build by Jahid · Founder Jahid · Email hidden · Free · No payment

- registry/fleet.json — one source: 20 agents (7 live / 13 planned), 27 skills, 28 tools
- registry/aom-source.json — the 55-record source (27 skills + 28 tools, all ready), cross-checked by the validator
- registry/proposed.json — 120 proposed skills / 12 categories, explicitly not live and not itemized
- scripts/smoke_mcp.py, scripts/release_policy.py, tests/ — MCP smoke, release gate, structural tests
- DEPLOYMENT_CHECKLIST.md + manual deploy workflow — approval-gated, no deploy bundled
- mcp/README.md — MCP usage and client config
- system/ — planner, fail-closed engine, read-only executors (registry counts, backend status, registry search, activity log, audit verify, plan preview), hash-changed audit, CLI/API (SYSTEM.md)
- tests/ include planner/engine/API/audit tests; npm run verify executes a real read-only plan
- web/ — Vite + React + TypeScript frontend (build: npm run verify, or npm run build from project root)
- devtools/ — Vite + React + TypeScript DevTools console (dashboard, registry, audit, plan, run, settings/theme); desktop bridge Start/Stop
- devdesktop/ — Electron shell for the built DevTools, static/API proxy, API auto-start/stop lifecycle, smoke test
- agents/ — README only; the data lives in fleet.json
- skills-tools/ — 27 live skills, 28 tools, 120 proposed separate
- protocols/ — A2A, 48 items (catalog count)
- capabilities/ — 90 (catalog count)
- system/ — 60 system parts
- mcp/fleet_server.py — read-only MCP (fleet.list, fleet.get, backend.status, registry.search, activity.log, audit.verify, plan.preview)
- scripts/build_index.py — generates index.html from fleet.json
- scripts/validate_fleet.py — counts, ids, YES invariants, page drift, registry/CI agreement
- .github/workflows/ci.yml — validator + read-only backend check, no deploy
- pc-autorun/ — catalog only, report-only
- skydrive-jahid/ — SkyDrive Jahid / OneDrive
- audit/ — checks and audit notes
- index.html — generated page: all agents, skills, tools, counts, live backend check
- registry.json — v3 machine registry
- CHANGELOG.md · STATUS.md

Rule: explicit Jahid YES before execution. Report-only PC check, stop nothing.