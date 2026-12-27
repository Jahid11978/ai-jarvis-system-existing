# JARVIS ULTIMATE v4.0 — standalone dashboard

This is the JARVIS ULTIMATE v4.0 React dashboard supplied with the request. It is a
standalone UI/demo, not the core fleet and not a production deployment.

- 12-agent mock roster: Commander, Researcher, Coder, Sentinel, Archivist, Voice,
  Trader, Automator, Vision, Planner, Knowledge, DevOps.
- Views: Dashboard, Chat, Agents, Memory, Terminal, Workflows, Knowledge, Settings.
- Data is local/mock. The terminal and UI actions are illustrative; this app does
  not execute deploys, sends messages, or touch the core system.
- The canonical core registry remains `registry/fleet.json` (20 agents: 7 live /
  13 planned). This dashboard is an additional interface, not a replacement.

## Run

```bash
npm install
npm run dev      # http://localhost:5173
npm run build    # static build in dist/
npm run preview  # serve the production build
```

`dist/` and `node_modules/` are ignored by git.