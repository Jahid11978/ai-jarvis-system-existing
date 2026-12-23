# System quick start

```bash
python -m system status
python -m system plan "check backend status"
python -m system run "check registry"
python -m system run "check registry" --execute
python -m system run "deploy the app" --execute        # needs YES (exit 2)
python -m system run "deploy the app" --execute --yes  # blocked: no executor (exit 3)
python -m system audit
```

The system reads `registry/fleet.json` (the single source), plans deterministically,
executes only registered read-only executors, and writes `state/audit.jsonl` with a
hash chain. Consequential actions require explicit `--yes` and a registered
executor; without an executor they stay blocked.

Run the checks:

```bash
python -m unittest discover -s tests -v
npm run verify
```

The local API is loopback-only: `python -m system serve`, then
`http://127.0.0.1:8765/status`.

Read `SYSTEM.md` for architecture, policy, API and limitations.