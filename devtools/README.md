# DevTools — jahid11978

Local developer console for the PC system. It reads the built fleet JSON and
calls the loopback API through `/api`.

## Run

```powershell
npm install
npm run dev          # http://127.0.0.1:5174
```

The dev server proxies `/api/*` to `127.0.0.1:8765`. Start the API with:

```powershell
python -m system serve
```

The dashboard shows API health and fleet counts. Registry searches the built
fleet (agents/skills/tools) and shows executor/read-only metadata. Audit calls
`/api/audit?verify=1` and shows entries only after the hash chain verifies. Plan
previews a plan without side effects. Run previews a plan; read-only plans can
execute, while consequential plans require a checkbox plus typed YES. The
executor gate still decides the final result.

## Build / preview

```powershell
npm run build
npm run preview      # http://127.0.0.1:4173
```

`prebuild` syncs `web/src/fleet.json` into `src/fleet.json`; the built app is
static. The desktop shell (`../devdesktop`) serves this build and proxies the
API.

## Guardrails

- No write executor is installed. A consequential run with YES is blocked until
  a write-capable executor is approved.
- The API stays loopback-only and unauthenticated; do not expose it.
- Audit never returns entries when verification fails.
- This app does not start, stop, or deploy anything by itself.

## Files

- `src/App.tsx` — views and gate-aware run flow
- `src/fleet.json` — generated copy of the live fleet (synced by `sync_fleet.mjs`)
- `vite.config.ts` — `/api` proxy to the local API