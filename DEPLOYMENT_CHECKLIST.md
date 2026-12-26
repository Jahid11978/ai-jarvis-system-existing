# Deployment checklist

Owner: Jahid · Private · Status: NOT DEPLOYED

No deployment has been performed. This file is the gate that must be completed
before any deployment, and every step needs the owner's explicit YES.

## 1. Pre-flight

- [ ] `python scripts/release_policy.py` passes
- [ ] `python scripts/validate_fleet.py` passes
- [ ] `python scripts/smoke_mcp.py` passes
- [ ] `python -m unittest discover -s tests -v` passes
- [ ] `npm run build` in `web/` passes
- [ ] `npm run devtools:build` and `npm run devdesktop:build` pass
- [ ] `npm run smoke:devtools` passes (API ownership/lifecycle: pre-existing left alone, started API stopped)
- [ ] If deploying the static frontend: Vercel Root Directory = `web`, Node 24, build `npm run build`, output `dist`
- [ ] `python -m system run "check registry" --execute` exits 0
- [ ] `python -m system run "deploy the app" --execute` exits 2 (needs YES)
- [ ] `python -c "from system.audit import verify; print(verify())"` reports ok
- [ ] Registry version and CHANGELOG entry match (`registry.json`)
- [ ] No secrets, `.env`, `node_modules`, `dist` or shortcuts are tracked
- [ ] Backup/export of the current registry and app exists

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