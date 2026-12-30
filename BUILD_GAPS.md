# Build gaps and prerequisites

Last audited: 2026-12-26 (local). `npm run audit` re-runs the read-only check.

## Build locally

- Python 3.12+ for the core; Node 20.19+ / npm 9+ for the JARVIS dashboard; git.
- `npm run build` — regenerate `index.html` and `agents/*.json` from the registry.
- `npm run jarvis:build` — build the standalone JARVIS ULTIMATE dashboard
  (`jarvis/`; run `npm ci` or `npm install` inside `jarvis/` first).
- `npm run verify` — registry/spec/page checks, MCP smoke, release gate, 79 tests,
  and a read-only core execution.
- `npm run audit` — report the local build and remaining gaps (exit 0; `--strict`
  fails only on a local build failure).

## Built and passing

- 20 agent specs: 20 live / 0 planned. All 13 Muse agents are activated by
  Jahid (2026-12-26) via `python scripts/activate_agents.py --all --yes`;
  activation updates registry/generated artifacts, with no runtime execution bundled.
- 55/55 skill/tool specs generated; 0/0 undefined fields. 6/28 tools are wired
  and read-only: TL-04 activity log, TL-05 skill search, TL-06 tool search,
  TL-11 file reader, TL-24 backend status, TL-26 CLI plan preview. The other 22
  are explicitly unwired.
- `index.html` current (unified control dashboard: 20 agents, 27 skills, 28 tools), MCP 17/17, 79 tests passing, JARVIS build passing.
- 198/198 catalog slots are scaffolded from registry counts (90 capabilities,
  48 protocols, 60 system parts); 0 are named/live. No catalog data was invented.
- 27/27 skills are indexed across 4 categories: Agents 7, Assistants 7,
  Workers 7, Bots 6 (via `collections/index.json` and category manifests).
- 120/120 proposed catalog slots are scaffolded across 12 groups of 10; 0 are
  named/live. The source defines the catalog but does not itemize names/details.

## Gaps / what is still needed

| Item | Current state | What is needed |
|---|---|---|
| Skill/tool specs | 55/55 specs generated; 0/0 undefined | 23/28 tools still unwired; integrations, credentials, scopes, and approval |
| Wired tools | 6/28 wired (all read-only) | 22 integrations: credentials, scopes, approval policy, and safety tests |
| Catalog slots | 198/198 slots scaffolded; 0 named, 0 live | Source names/details; do not invent here |
| Proposed skills | 120/120 slots scaffolded; 0 named, 0 live | Source names/details; remain proposed and unverified until promoted |
| Planned agents | 0/20 planned; 20/20 live | Activation recorded; runtime execution still not bundled |
| Deployment | Not deployed | Target/environment/rollback plan + owner YES |
| GitHub/Supabase/Vercel | No auth/link/ownership confirmed | Credentials or project/ref/ownership details; never guessed |
| Real model/tool execution | Core is read-only/local | Provider credentials and an approved execution policy |
| PC autorun/stop/change | Report-only | Owner YES per item; no silent background operation |

## External blockers

- Deployment/approval/rollback: owner YES + target/environment/rollback.
- GitHub rename/privacy/transfer/repoint/push: GitHub auth/token.
- Supabase: project/ref or reconnect.
- Vercel: project link / ownership confirmation.
- No credentials are guessed; no deploy/push/rename/transfer has been performed.