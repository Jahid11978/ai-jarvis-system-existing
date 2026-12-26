# Deployment checklist

Owner: Jahid · Private · Status: NOT DEPLOYED

No deployment has been performed. This file is the gate that must be completed
before any deployment, and every step needs the owner's explicit YES.

## 1. Pre-flight — local checks (checked 2026-12-26)

- [x] `python scripts/release_policy.py` passes
- [x] `python scripts/validate_fleet.py` passes
- [x] `python scripts/smoke_mcp.py` passes (17/17 JSON-RPC behaviours)
- [x] `python -m unittest discover -s tests -v` passes (44 tests)
- [x] `npm run build` in `web/` passes
- [x] `npm run devtools:build` and `npm run devdesktop:build` pass
- [x] `npm run smoke:devtools` passes (API ownership/lifecycle: pre-existing left alone, started API stopped)
- [x] If deploying the static frontend: Vercel Root Directory = `web`, Node 24, build `npm run build`, output `dist` (`web/vercel.json`)
- [x] `python -m system run "check registry" --execute` exits 0
- [x] `python -m system run "deploy the app" --execute` exits 2 (needs YES)
- [x] `python -c "from system.audit import verify; print(verify())"` reports ok (343 entries)
- [x] Registry version and CHANGELOG entry match (`registry.json`)
- [x] No secrets, `.env`, `node_modules`, `dist` or shortcuts are tracked
- [x] Backup/export of the current registry and app exists (`audit/2026-12-26-backup.md`)

Remaining below require explicit owner approval / external credentials and are intentionally open:

## 2. Approval

- [ ] Owner reviews the diff and says YES explicitly
- [ ] Deployment target and environment are named
- [ ] Rollback target is named

## 3. Deploy (only after approval)

- [ ] Run the approved deploy command in the approved environment
- [ ] Confirm the release gate ran in the deploy workflow
- [ ] Record the commit SHA and timestamp

## 4. Verify

- [ ] Registry and counts load from the deployed origin
- [ ] MCP server responds to `fleet.list`, `fleet.get`, `backend.status`, `registry.search`, `activity.log`, `audit.verify`, and `plan.preview`
- [ ] Backend status endpoint responds read-only
- [ ] Frontend build is served and the browser shows 20/27/28
- [ ] No error logs in the first minutes

## 5. Rollback

- [ ] Previous artifact/commit is retained
- [ ] Rollback command is known and tested in a non-production setting
- [ ] If verification fails: stop, roll back, report; do not patch live

## Rules

- Report-only on the PC; stop nothing.
- No production changes without explicit owner approval.
- No secrets in the repository, logs or chat.
- A failed check is a stop, not a warning.