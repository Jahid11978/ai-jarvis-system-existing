# Structure

Single source: `registry/fleet.json` (20 agents, 27 skills, 28 tools).
The AOM source and the 120-skill catalog are kept beside it for provenance.

```text
registry/
  fleet.json            live data: agents, skills, tools, counts, MCP tools
  aom-source.json       the 55-record source (27 + 28, all ready)
  proposed.json         120 proposed skills / 12 categories, not live
  registry.json         root summary and pointers

system/                 the orchestration system
  planner.py            goal -> recon/act/verify plan
  engine.py             policy, step execution, stop conditions
  executors.py          read-only executors (registry counts, backend status, registry search, activity log, audit verify, plan preview)
  audit.py              append-only hash-changed JSONL
  cli.py                python -m system ...
  api.py                loopback HTTP API
  __main__.py           python -m system entry

mcp/                    read-only MCP server and usage docs
devtools/               Vite/React/TS DevTools console (dashboard, registry, audit, plan, run, settings/theme)
devdesktop/             Electron shell, static/API proxy, managed API lifecycle (start/stop only its own child), smoke test
web/                    Vite/React dashboard (generated fleet JSON)
scripts/                validators, page builder, sync, MCP smoke, release gate
tests/                  policy, engine, API and repo-structure tests
.github/workflows/      ci.yml (verification) + deploy.yml (manual gate)
state/                  runtime audit log (gitignored)

agents/ skills-tools/ protocols/ capabilities/ system/ (README)
  conceptual indexes. The data lives in registry/fleet.json; system/ is the code.

root:
  index.html            generated dashboard (do not edit by hand)
  README.md              start here
  ALL-IN-ONE.md          everything in one page
  STATUS.md              current state
  CHANGELOG.md           version history
  DEPLOYMENT_CHECKLIST.md / .github/workflows/deploy.yml
                        manual, approval-gated; no deploy bundled
  SYSTEM.md / STRUCTURE.md / STRUCTURE map
```

Rules: one human authority (Jahid); explicit YES before consequential execution;
fail-closed; report-only on the PC; no secrets in git.