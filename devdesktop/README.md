# DevDesktop — jahid11978

`devdesktop` is an Electron shell for the DevTools console. It serves the built
`devtools/dist` app on loopback and proxies `/api/*` to the local system API on
`127.0.0.1:8765`. The desktop app can start that read-only API if it is not
already running, and stops it again on quit if it started it. **Stop desktop API**
in Settings stops only that desktop-started child; an API that was already running
is left untouched.

## Requirements

- Windows 11 (or a desktop OS with Electron support)
- Node.js 20+ and npm
- Python 3.10+ with the `system` package runnable from the repository root

## Build and run

From the repository root:

```powershell
npm --prefix devtools install
npm --prefix devdesktop install
npm --prefix devdesktop run build
npm --prefix devdesktop start
```

`npm --prefix devdesktop start` builds the DevTools app and launches Electron.
The window opens at `http://127.0.0.1:<random>` with the DevTools console.

The API is started automatically if `/status` is unreachable. If Python is not
on PATH, start it manually from the repository root:

```powershell
python ai-jarvis.py serve
```

Then use **Start local API** / **Stop desktop API** in Settings (or
**Start API** / **Refresh** in the top bar).

## What it can and cannot do

- It can read the registry, audit the hash chain, preview plans, and execute the
  registered read-only tools.
- It can stop the read-only API process it started (never an external API).
- It cannot create a write executor, send, deploy, delete, or spend. A
  consequential run with YES is still blocked by the executor gate.
- The API remains loopback-only and unauthenticated. Do not expose port 8765 or
  the desktop window to a network. The desktop proxy is local-only.
- The proxy rewrites `Host` and removes browser `Origin`/`Referer` so the API's
  same-origin checks accept the desktop's local origin. It does not change the
  request body or the `execute`/`yes` flags.

## Tests

```powershell
npm --prefix devdesktop run smoke
```

The smoke starts the API if needed, builds/serves the static app, checks the
proxy, runs a read-only goal, attempts a blocked consequential goal, checks the
origin rewrite, and checks API ownership/lifecycle: a pre-existing API is left
alone, while an API the smoke started is stopped and verified down. The Electron
launch/quit check (CDP page close) stops the API the desktop started.

## Files

- `main.js` — Electron window and API lifecycle.
- `preload.js` — safe IPC bridge: `startApi`, `stopApi`, `getApiStatus`.
- `server.js` — static server + `/api` proxy, also runnable standalone.
- `api.js` — loopback health check and read-only API process manager.
- `smoke.mjs` — end-to-end local check.