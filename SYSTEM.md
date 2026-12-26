# The system

jahid11978 PC System is a local, registry-driven orchestration system. It plans a
goal, applies a fail-closed policy, runs only registered read-only executors, and
writes a hash-changed audit trail. It does not browse, send, deploy, or change the
machine on its own.

## Architecture

```text
goal (CLI or API)
   |
   v
planner.py      deterministic 3-step plan: recon -> act -> verify
   |
   v
policy          read vs consequential; YES required; no executor = blocked
   |
   +--> executors.py   registry.counts/registry_search/activity_log/audit_verify/plan_preview
                     (local, read-only), backend.status (read-only HTTP)
   |
   v
engine.py       executes step by step, stops at the first gate/block
   |
   +--> audit.py    append-only JSONL, SHA-256 hash chain
   |
   v
results + exit codes (0 ok, 2 needs YES, 3 blocked)
```

Supporting surfaces:

- `mcp/fleet_server.py` — read-only MCP (fleet.list, fleet.get, backend.status,
  registry.search, activity.log, audit.verify, plan.preview).
  It is not an executor; it exposes the registry and a health check.
- `web/` — static dashboard generated from `registry/fleet.json`.
- `scripts/` — validators, page builder, MCP smoke test, release gate.
- `.github/workflows/ci.yml` — verification on push/PR. `deploy.yml` is manual
  and gated; it contains no deploy command.

## Commands

```bash
python -m system status
python -m system status --live
python -m system plan "check backend status"
python -m system run "check registry"                 # dry run
python -m system run "check registry" --execute       # read-only execution
python -m system run "deploy the app" --execute       # exit 2: needs YES
python -m system run "deploy the app" --execute --yes # exit 3: blocked (no executor)
python -m system audit --limit 20
python -m system serve                               # http://127.0.0.1:8765
```

Exit codes: `0` ok/dry run, `1` error, `2` YES required, `3` blocked.

## Policy

- A step is `consequential` when the goal mentions deploy/release/send/post/
  publish/delete/remove/write/edit/payment/purchase/upgrade/migrate/etc., or the
  selected agent is planned (requires YES).
- Without `--execute`, nothing runs; the plan is printed and audited as `dry_run`.
- With `--execute`, read-only steps run only if an executor is registered.
- `--yes` passes the YES gate. It does not create a missing executor. A
  consequential step with no executor is still `blocked`.
- Executors are read-only by design: registry counts, backend health,
  registry search, activity log, audit verification and plan preview. Add no
  executor that writes, sends, deploys, or spends without a separate
  owner-approved design and audit.

## Read-only tools

The registry exposes these read-only capabilities through the planner and MCP:

- `registry_search` — search agents, skills, or tools by id/name/category
  (TL-05/TL-06).
- `activity_log` — recent audit entries plus hash-chain verification (TL-04).
- `audit_verify` — verify the audit hash chain (TL-04 audit action).
- `plan_preview` — build a plan without executing it (TL-26 CLI action).

They are in the engine's read-only allowlist. A consequential goal that uses
one (for example “delete the activity log”) still blocks, because the tool
cannot perform the write.

## Audit

`state/audit.jsonl` (gitignored) is append-only. Each entry has `prev` and
`hash`; SHA-256 covers the entry without its hash. Verify with:

```bash
python - <<'PY'
from system.audit import verify
print(verify())
PY
```

Every dry run, gate, block and execution is recorded with the plan hash.

## API

Loopback only (`127.0.0.1:8765`), no auth, no deploy:

- `GET  /status` — counts
- `POST /plan`  `{"goal": "..."}` — plan
- `POST /run`   `{"goal": "...", "execute": false, "yes": false}` — run
- `GET  /audit?limit=20` — recent entries

`/run` returns 403 for `needs_yes` or `blocked`; 200 for `dry_run`/`executed`.

## MCP

The MCP server remains read-only and separate:

```bash
python mcp/fleet_server.py
python scripts/smoke_mcp.py
```

It exposes `fleet.list`, `fleet.get`, `backend.status`, `registry.search`,
`activity.log`, `audit.verify`, and `plan.preview`. It does not execute plans.

## DevTools / DevDesktop

`devtools/` is a Vite/React/TypeScript console with Dashboard, Registry, Audit,
Plan, Run, and Settings views. The Settings tab adds theme selection
(system/light/dark, persisted) and a Local API panel; the desktop bridge powers
Start/Stop, and the About/gate panel repeats the read-only limit. It reads the
built fleet JSON and calls the loopback API
through `/api` (Vite proxy in development). Audit loads entries only after the
API verifies the hash chain. Run previews a plan first; read-only plans execute,
and consequential plans require an explicit checkbox plus typed YES. The console
never bypasses the executor gate.

`devdesktop/` is an Electron shell that serves the built DevTools app and
proxies `/api/*` to `127.0.0.1:8765`. It rewrites the upstream `Host` and
strips browser `Origin`/`Referer` so the API's local-origin checks accept the
desktop origin; it forwards the body and `execute`/`yes` flags unchanged. It can
start the read-only API if needed and stops it on quit if it started it.

The DevTools **Settings** tab adds theme selection (system/light/dark, persisted
in the browser) and a Local API panel: Start/Stop is available only through the
desktop bridge, and **Stop desktop API** stops only the API process this desktop
started; an external API is left alone. The About/gate panel keeps the read-only
executor limit visible. The smoke checks that ownership rule: a pre-existing API
is not stopped, while a started API is stopped on cleanup and on Electron quit.

```powershell
npm --prefix devtools install
npm --prefix devtools run dev          # http://127.0.0.1:5174
npm --prefix devdesktop install
npm --prefix devdesktop start          # builds DevTools, opens Electron, starts API if needed
npm run devdesktop:build               # builds DevTools/DevDesktop
npm --prefix devdesktop run smoke      # static UI, proxy, read-only run, blocked run, origin rewrite, API lifecycle
```

The console remains read-only: there is no write executor. A consequential run
with YES is still blocked until a write-capable executor is approved. The API
and desktop proxy stay loopback-only; do not expose them. The engine and API
also fail closed on non-boolean `execute`/`yes` values (`ValueError`/HTTP 400).

## Limitations

- No LLM call and no natural-language understanding; keyword intent mapping.
- No external write/send/deploy tool adapters. Adding one is a code change
  with its own risk review; the local read-only tools above are built.
- The backend check is a health/read call, not a command console.
- The API is loopback-only and unauthenticated; do not expose it.
- The dashboard stays static; it reads the registry, not this engine.

## Tests and CI

```bash
python -m unittest discover -s tests -v
npm run verify
```

CI runs the validator, MCP smoke, release gate, unit tests (including the system
planner/engine/API tests), and the read-only backend check.