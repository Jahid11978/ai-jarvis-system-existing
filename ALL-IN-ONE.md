# jahid11978 PC System v3 — All In One

Build by Jahid · Founder Jahid · Email hidden · Free · No payment

- registry/fleet.json — one source: 20 agents (7 live / 13 planned), 27 skills, 28 tools
- web/ — Vite + React + TypeScript frontend (build: cd web && npm run build)
- agents/ — README only; the data lives in fleet.json
- skills-tools/ — 27 live skills, 28 tools, 120 proposed separate
- protocols/ — A2A, 48 items (catalog count)
- capabilities/ — 90 (catalog count)
- system/ — 60 system parts
- mcp/fleet_server.py — read-only MCP (fleet.list, fleet.get, backend.status)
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