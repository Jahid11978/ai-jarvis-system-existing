# Build gaps and prerequisites

Last audited: 2026-12-30 (local). `npm run audit` re-runs the read-only check.

## Build locally

- Python 3.12+ for the core; Node 20.19+ / npm 9+ for the JARVIS dashboard; git.
- `npm run build` — regenerate `index.html` and `agents/*.json` from the registry.
- `npm run jarvis:build` — build the standalone JARVIS ULTIMATE dashboard
  (`jarvis/`; run `npm ci` or `npm install` inside `jarvis/` first).
- `npm run verify` — registry/spec/page checks, MCP smoke, release gate, 97 tests,
  and a read-only core execution.
- `npm run audit` — report the local build and remaining gaps (exit 0; `--strict`
  fails only on a local build failure).

## Built and passing

- 20 agent specs: 20 live / 0 planned. All 13 Muse agents are activated by
  Jahid (2026-12-26) via `python scripts/activate_agents.py --all --yes`;
  activation updates registry/generated artifacts, with no runtime execution bundled.
- 55/55 skill/tool specs generated; 0/0 undefined fields. 14/28 tools are wired
  and read-only: TL-01 command preview, TL-03 agent inspection, TL-04 activity log,
  TL-05 skill search, TL-06 tool search, TL-07 public GitHub read, TL-08 local analytics,
  TL-11 file reader, TL-12 SQLite read-only query, TL-22 local report draft,
  TL-24 backend status, TL-25 MCP status, TL-26 CLI plan preview, and TL-27
  local SDK surface. The other 14 are explicitly unwired.
- `index.html` current (unified control dashboard: 20 agents, 27 skills, 28 tools), MCP 17/17, 97 tests passing, JARVIS build passing, Dependabot 0 open / 72 closed, and `jarvis` audit 0 high/critical.
- 198/198 catalog entries are cataloged from catalogs/source.json (90 capabilities,
  48 protocols, 60 system parts); 0 are live. The entries name the architecture
  components, but they are not promoted as live capabilities.
- 27/27 skills are indexed across 4 categories: Agents 7, Assistants 7,
  Workers 7, Bots 6 (via `collections/index.json` and category manifests).
- 120/120 proposed skills are cataloged from proposed/source.json across 12
  groups of 10; 0 are live. They are named proposals, still unverified until
  promoted.
- Integration gate: 14 unwired tools are mapped in `integrations/source.json`;
  10 need credentials, 4 need approval, and 0 has no executor. This is a
  read-only readiness manifest, not an external call.
- Deployment: `DEPLOYMENT_CHECKLIST.md` records target/environment/rollback,
  the manual GitHub gate, and the observed Supabase/Vercel status. No deploy was run.

## Gaps / what is still needed

| Item | Current state | What is needed |
|---|---|---|
| Skill/tool specs | 55/55 specs generated; 0/0 undefined | 14/28 tools still unwired; integrations, credentials, scopes, and approval |
| Wired tools | 14/28 wired (all read-only) | 14 integrations: credentials, scopes, approval policy, and executor gaps |
| Catalog slots | 198/198 entries cataloged; 0 live | Source catalog added; promote only after review |
| Proposed skills | 120/120 proposals cataloged; 0 live | Source proposals added; remain proposed and unverified until promoted |
| Planned agents | 0/20 planned; 20/20 live | Activation recorded; runtime execution still not bundled |
| Deployment | Not deployed | Target/environment/rollback plan + owner YES |
| GitHub/Supabase/Vercel | GitHub remote auth works; Supabase OAuth connected; Vercel account/projects found | Supabase project ref; Vercel build/project alignment for the ERROR deployments; rename/transfer only with explicit intent |
| Real model/tool execution | Core is read-only/local | Provider credentials and an approved execution policy |
| PC autorun/stop/change | Report-only | Owner YES per item; no silent background operation |

## External blockers

- Deployment/approval/rollback: owner YES + target/environment/rollback.
- GitHub rename/privacy/transfer/repoint/push: GitHub auth/token.
- Supabase: project/ref or reconnect.
- Vercel: project link / ownership confirmation.
- No credentials are guessed; no deploy/rename/transfer has been performed. Remote `main` was backed up to `backup/remote-main-4d736465` and force-rebuilt from `928c2679`; this commit records the rebuild.