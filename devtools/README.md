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

The **Settings** tab adds theme selection (system/light/dark, persisted in
localStorage) and a Local API panel. Start/Stop is available only through the
desktop bridge; **Stop desktop API** stops only the API process the desktop
started, and the panel says when the API is external and therefore not stopped.
The About/gate panel repeats the read-only executor limit.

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
- The standalone console has no desktop bridge and does not start, stop, or
  deploy anything. The desktop shell can start/stop the API it started;
  **Stop desktop API** only stops that child, never an external API.

## Files

- `src/App.tsx` — views, theme/settings, gate-aware run flow, and desktop API lifecycle
- `src/styles.css` — dark/light theme tokens and settings layout
- `src/fleet.json` — generated copy of the live fleet (synced by `sync_fleet.mjs`)
- `vite.config.ts` — `/api` proxy to the local API