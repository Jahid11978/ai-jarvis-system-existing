# AI-JARVIS-ALL-IN-ONE

**Version:** 3.3.0 · **Owner:** Jahid · **Build by:** Jahid · **Status:** local, read-only core, not deployed

One master file for the jahid11978 / AI-Jarvis system: what it is, how to run
the single-file core, the registry counts, the policy/audit rules, the MCP and
DevTools/DevDesktop surfaces, the deployment gate, and the current status.

---

## 1. Start here

The core is one executable:

```bash
python ai-jarvis.py status
python ai-jarvis.py plan "check registry"
python ai-jarvis.py run "check registry"                 # dry run
python ai-jarvis.py run "check registry" --execute        # read-only execution
python ai-jarvis.py run "deploy the app" --execute         # exit 2: needs YES
python ai-jarvis.py run "deploy the app" --execute --yes   # exit 3: blocked (no executor)
python ai-jarvis.py audit --limit 20
python ai-jarvis.py serve                                 # http://127.0.0.1:8765
```

The system reads `registry/fleet.json` (single source), plans deterministically,
executes only registered read-only executors, and writes `state/audit.jsonl`
with a hash chain. Consequential actions require explicit `--yes` and a
registered executor; without an executor they stay blocked. There is no write,
send, deploy, or spend executor by design.

The legacy `system/` package is archived under `archive/duplicates/system/` after
the single-file core was verified; `ai-jarvis.py` is the canonical core.

## 2. What the system contains

- **Registry:** `registry/fleet.json` — 20 agents (20 live / 0 planned; Muse 01–13
  activated 2026-12-26), 27 skills,
  28 tools. `registry/aom-source.json` is the 55-record source (27 + 28);
  55/55 skill/tool specs are generated (0/0 undefined), 13 tools are
  wired/read-only, and 15 are unwired. `registry/proposed.json` holds 120 proposed
  entries across 12 categories, explicitly not live; `catalogs/source.json` and
  `proposed/source.json` are the source manifests.
- **Core:** `ai-jarvis.py` — planner, fail-closed engine, read-only executors,
  hash-changed audit, CLI, and loopback API.
- **JARVIS ULTIMATE dashboard:** `jarvis/` — standalone React/Vite 12-agent demo
  (mock data; not the core fleet, no deploy/send execution). Build with
  `npm --prefix jarvis run build`; run with `npm --prefix jarvis run dev`.
- **MCP:** merged into `ai-jarvis.py mcp` (read-only JSON-RPC; smoke 17/17).
- **UI:** merged into `ai-jarvis.py serve` at `http://127.0.0.1:8765/` (registry stats, plan/run, audit).
The old `web/`, `devtools/`, `devdesktop/`, and `mcp/` frontends are archived under
`archive/duplicates/frontends/`; the single-file core is canonical.
- **Scripts/tests:** validators, release gate, MCP smoke, unit tests, and a
  read-only core execution; CI. No deploy command is bundled.
- **Build/audit:** `npm run build` regenerates `index.html` and agent specs;
  `npm run audit` reports local build/gaps; `npm run jarvis:build` builds the
  standalone dashboard. See `BUILD_GAPS.md`.

The legacy `system/` package and the old `web/`, `devtools/`, `devdesktop/`, and
`mcp/` frontends are archived; the single-file core is canonical.

## 3. Architecture

```text
goal (CLI or API)
   |
   v
plan            deterministic 3 steps: recon -> act -> verify
   |
   v
policy          read vs consequential; YES required; no executor = blocked
   |
   +--> executors   registry.counts, backend.status, registry_search,
   |                activity_log, audit_verify, plan_preview (read-only)
   |
   v
engine          executes step by step, stops at the first gate/block
   |
   +--> audit     append-only JSONL, SHA-256 hash chain
   |
   v
results + exit codes (0 ok, 2 needs YES, 3 blocked)
```

`ai-jarvis.py` contains all of the above. The API is loopback-only
(`127.0.0.1:8765`), unauthenticated; do not expose it.

## 4. Policy and audit

- A step is `consequential` when the goal mentions deploy/release/send/post/
  publish/delete/remove/write/edit/payment/purchase/upgrade/migrate/etc., or the
  selected agent is planned (requires YES).
- Without `--execute`, nothing runs; the plan is printed and audited as `dry_run`.
- With `--execute`, read-only steps run only if an executor is registered.
- `--yes` passes the YES gate. It does not create a missing executor. A
  consequential step with no executor is still `blocked`.
- Executors are read-only by design. Add no executor that writes, sends, deploys,
  or spends without a separate owner-approved design and audit.
- `state/audit.jsonl` is append-only; each entry has `prev` and `hash`; SHA-256
  covers the entry without its hash. Verify with `python ai-jarvis.py audit`.
- Fail closed on non-boolean `execute`/`yes` (`ValueError`/HTTP 400).

## 5. MCP

The MCP server remains read-only and separate:

```bash
python mcp/fleet_server.py
python scripts/smoke_mcp.py
```

It exposes `fleet.list`, `fleet.get`, `backend.status`, `registry.search`,
`activity.log`, `audit.verify`, and `plan.preview`. It does not execute plans.
The stdio JSON-RPC layer returns `-32700`/`-32600`/`-32602` for invalid/malformed
requests and contains per-request errors; smoke is 17/17.

## 6. Built-in UI / MCP / single file

- `ai-jarvis.py serve` — loopback UI at `http://127.0.0.1:8765/` with registry
  stats, plan/run, audit, and JSON endpoints.
- `ai-jarvis.py mcp` — read-only JSON-RPC (stdio) exposing the same 17
  `fleet.*`/`registry.*`/`activity.log`/`audit.verify`/`plan.preview` tools;
  smoke is 17/17.
- The old `web/`, `devtools/`, `devdesktop/`, and `mcp/` frontends are archived
  under `archive/duplicates/frontends/`; the single-file core is canonical.

Builds/verify: `python ai-jarvis.py ...`, MCP smoke, release gate, unit tests,
and a read-only core execution. `npm run verify` runs the full local gate.

## 7. Deployment gate (not deployed)

The manual `.github/workflows/deploy.yml` remains the gate. Local pre-flight was
checked on 2026-12-26: release policy, validator, MCP 17/17, 44 tests,
single-file core execution exit 0, deploy gate exit 2, audit verify ok, no
forbidden files, and a backup at `audit/2026-12-26-backup.md`. Approval, deploy,
verify-in-production, and rollback remain open and require the owner's explicit
YES plus a target/environment/rollback. GitHub/Supabase/Vercel operations need
credentials/links.

## 8. Status / changes

## v3.3.0

- v3.3.0 (2026-12-23): system core, audit, CLI/API, read-only executors,
  web, MCP; registry consolidation.
- Unreleased (2026-12-26): strict boolean gate, MCP malformed-request hardening,
  single-file UI/MCP consolidation, frontends archived, validators/CI/package
  updated, deployment pre-flight check, backup, standalone JARVIS ULTIMATE
  dashboard added (12-agent mock UI; build passes).
- Current: `index.html` is the unified control dashboard (20 agents 20 live /
  0 planned, 27 skills 7/7/7/6, 28 tools, 198/198 catalog entries cataloged
  0 live, 120/120 proposed entries cataloged (0 live); 97 tests; MCP 17/17;
  single-file core executes read-only; JARVIS
  dashboard builds; no deploy. Dependabot: 0 open / 72 closed; `jarvis` audit
  0 high/critical. Remaining build gaps are in `BUILD_GAPS.md`.

## 9. Build prerequisites / blocked / external

Local build prerequisites: Python 3.12+, Node 20.19+ / npm 9+, and git. Run
`npm run build` for generated artifacts, `npm run audit` for the local/gap report,
`npm run verify` for the full gate, and `npm run jarvis:build` for the dashboard.

Remaining build gaps: 55/55 skill/tool specs are generated (0/0 undefined) but
14/28 tools are unwired; 198/198 catalog entries are cataloged (0 live);
0/20 agents are planned (all 20 live); 120 proposed entries are not live.
See `BUILD_GAPS.md` for the table. The local build is not blocked by these; they
need source data or owner approval.

- Deployment/approval/rollback: owner YES + target/environment/rollback.
- GitHub: auth works for this remote; rename/privacy/transfer/repoint still need explicit owner intent.
- Supabase: OAuth connected; project ref is still required for read-only SQL.
- Vercel: connected account and projects found; two production deployments are ERROR, so build/project alignment is needed before redeploy.
- Integration gates: 14 unwired tools are documented as 10 credential, 4 approval, and 0 blocked-no-executor gates.
- No credentials are guessed; no deploy/rename/transfer has been performed. Remote `main` was backed up to `backup/remote-main-4d736465` and force-rebuilt from `928c2679`; this commit records the rebuild.

---
