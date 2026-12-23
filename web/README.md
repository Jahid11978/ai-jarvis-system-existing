# Fleet Frontend

Vite + React + TypeScript frontend for the JAHIDS.AI fleet. It reads `registry/fleet.json`
(a build-time copy lands in `web/src/fleet.json`) and optionally checks the live backend.

## Commands

```bash
npm install
npm run dev       # dev server
npm run build     # sync fleet.json, type-check, production build to web/dist
npm run preview   # serve the production build locally
```

From the project root, `npm run build` / `dev` / `preview` do the same and install the
frontend dependencies automatically if they are missing (`npm run setup` forces a clean install).

## Notes

- Read-only: displays agents, skills, tools, counts and MCP/CI metadata.
- The "Check live backend" button calls the URL in `fleet.json`; it never changes anything.
- `base: './'` lets `dist/` be hosted from any subpath.
- `node_modules/` and `dist/` are gitignored.