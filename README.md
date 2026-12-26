# jahid11978 PC System v3.3.0

My own PC system. Founder: Jahid. Build by Jahid. Email hidden.
Free forever · No payment · No card

Start: Desktop\jahid11978-START-HERE.md
Open: index.html (generated from registry/fleet.json — search, live backend check)
Registry: registry/fleet.json — 20 agents (7 live / 13 planned), 27 skills, 28 tools
Source: registry/aom-source.json — the 55-record AOM (27 skills + 28 tools, all ready), cross-checked by the validator
Proposed: registry/proposed.json — 120 skills across 12 categories, explicitly not live and not itemized
Frontend: web/ — Vite + React + TypeScript (npm run build, or npm run build from project root)
DevTools: devtools/ — Vite + React + TypeScript console (Dashboard, Registry, Audit, Plan, Run, Settings); npm --prefix devtools run dev
DevDesktop: devdesktop/ — Electron shell that serves the built DevTools and proxies /api to the local API; npm --prefix devdesktop start
MCP: mcp/fleet_server.py — fleet.list, fleet.get, backend.status, registry.search, activity.log, audit.verify, plan.preview (read-only); see mcp/README.md
System: python -m system ... — planner, read-only executors (registry counts, backend status, registry search, activity log, audit verify, plan preview), hash-changed audit, CLI/API (SYSTEM.md)
- Checks: `npm run verify` (validate + MCP smoke + release gate + unit/system tests + DevTools/DevDesktop builds + desktop smoke + web build); `npm run devtools:build`; `npm run smoke:devtools`
CI: .github/workflows/ci.yml (validator, MCP smoke, release gate, tests, read-only backend; no deploy)
Deploy: .github/workflows/deploy.yml (manual, DEPLOY confirmation) + DEPLOYMENT_CHECKLIST.md
All sections: ALL-IN-ONE.md · Status: STATUS.md · Changes: CHANGELOG.md

## Rules
- One human authority: Jahid
- Explicit YES before execution
- Fail-closed, no silent autonomy
- PC check report-only: stop nothing without Jahid YES for that item
- Overdue / blocked first

## Checked 2026-12-26
- PC jahid online, Windows 11, Teams running, OneDrive/SkyDrive syncing
- Backend health OK, 7 of 7 agents active, 27 skills, 28 tools
- MCP smoke 17/17 JSON-RPC behaviours (invalid JSON/malformed params included); backend returns 200
- Release policy passes; no secrets or forbidden files tracked
- Folder copy backup blocked by Muse sandbox; audit snapshot saved inside audit/
- DevTools/DevDesktop builds and smoke pass; `npm run verify` includes both plus the web build

## Stack / deployment

This app uses Python + Vite/React. It does not use Next.js or Supabase. Vercel can
host the static `web/` dashboard with Root Directory `web`, Node 24, build
`npm run build`, and output `dist`; the Python API, MCP server, and DevDesktop
stay local. The connected Vercel/Supabase projects in this workspace
(`agent-swarm` / `financial-dashboard`) are separate apps, not this repo.

## DevTools / DevDesktop checks 2026-12-26
- DevTools production build OK (tsc + Vite)
- DevDesktop build OK (`npm run devdesktop:build`)
- Strict boolean execute/yes gate (non-boolean flags fail closed) with engine/API tests
- DevTools Settings tab: theme (system/light/dark, persisted), Local API Start/Stop via the desktop bridge, About/gate
- DevDesktop smoke PASS: static UI, API proxy, read-only run, blocked consequential run, origin rewrite, API ownership/lifecycle (started API stopped; pre-existing API left alone)
- Electron 45.8.2 launches the window, auto-starts the read-only API, and stops it on quit (verified by closing the DevTools window over CDP)
- Browser-verified: Settings theme light; read-only run executed; explicit-YES consequential run blocked by the read-only executor; no console errors