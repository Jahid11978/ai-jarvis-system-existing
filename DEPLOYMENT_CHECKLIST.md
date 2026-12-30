# Deployment checklist — jahid11978 PC System

Status: **local build ready; no deployment performed.** This file is a gate, not a
deploy command.

## Required before any deploy

- [ ] Target/environment named (preview, staging, or production).
- [ ] Rollback point identified (previous deployment/state and verification path).
- [ ] Owner YES recorded for this specific deploy.
- [ ] `npm run verify` passes locally.
- [ ] `npm run audit` shows no local build failures.
- [ ] Production secrets/environment configured without committing values.
- [ ] Post-deploy health check and incident owner defined.

## Current local state

- 20/20 agents live, 27 skills, 28 tools; 14/28 tools wired/read-only; 14 gated integrations.
- 198/198 catalog entries cataloged, 0 live; 120/120 proposals cataloged, 0 live.
- 97 tests passing; MCP smoke 17/17; release policy passes; Dependabot 0 open / 72 closed; `jarvis` audit 0 high/critical.
- Build artifacts generated; no deploy command is bundled.

## External status observed 2026-12-30

- GitHub: `origin` is `https://github.com/Jahid11978/ai-jarvis-system.git` and
  read/auth access works. Rename/privacy/transfer/repoint still require explicit
  owner intent; remote `main` was backed up to `backup/remote-main-4d736465` and force-rebuilt from `928c2679`; this commit records the rebuild.
- Supabase: OAuth connection is active, but a project ref is required for
  read-only SQL. Do not guess a ref.
- Vercel: two projects (`jahids-ai-agent`, `jahids-ai-all`) were found; their
  latest production deployments are in `ERROR`. `jahids-ai-agent` failed with
  `missing_root_layout` (`npm run build` exited 1); `jahids-ai-all` failed with
  `module_not_found` (`npm install` exited 1). Both report `nextjs` and are not
  this repository's Vite/Python core; build/project alignment and a rollback
  point are required before redeploying. Vercel's git deployment context shows
  neither project linked to a repository, so the source/build configuration is
  not available to patch from here.

## PC actions

- Report-only by default: process/service/disk/status checks do not change anything.
- Stop, disable, autorun, restore, or any PC change requires item-level owner YES,
  a rollback plan, and an audit entry. No silent background operation.

## Deploy order

1. Confirm target/environment/rollback and owner YES.
2. Run `npm run verify` and `npm run audit`.
3. Build/preview the intended target; verify health.
4. Promote only if the preview passes and the rollback point is recorded.
5. Verify production, then record the result and any rollback need.