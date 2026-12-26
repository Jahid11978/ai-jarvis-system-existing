# jahid-fleet MCP

Read-only Model Context Protocol server (stdio, JSON-RPC 2.0) for the JAHIDS.AI
fleet. It serves `registry/fleet.json` and one health check. It starts nothing,
stops nothing, edits nothing and deploys nothing; the owner's explicit YES gate
stays intact.

## Tools

| Tool | Does | Read-only |
|---|---|---|
| `fleet.list` | Counts plus every agent, skill and tool (compact fields) | yes |
| `fleet.get` | One record by id (`SK-01`, `TL-01`, or an agent id) | yes |
| `backend.status` | GET the live `/status` endpoint and report the JSON | yes |
| `registry.search` | Search agents, skills, or tools by id/name/category | yes |
| `activity.log` | Recent audit entries plus hash-chain verification | yes |
| `audit.verify` | Verify the audit hash chain | yes |
| `plan.preview` | Build a plan without executing it | yes |

Server: `jahid-fleet 1.1.0`, protocol `2024-11-05`.

## Run

```bash
python mcp/fleet_server.py
```

Speak JSON-RPC 2.0 on stdin/stdout, one message per line. Smoke test:

```bash
python scripts/smoke_mcp.py
```

Expected: `SMOKE MCP: PASS (17/17 JSON-RPC behaviours; backend reported separately)`.

## Claude Desktop

Add to `claude_desktop_config.json` (adjust the path):

```json
{
  "mcpServers": {
    "jahid-fleet": {
      "command": "python",
      "args": ["/absolute/path/to/mcp/fleet_server.py"]
    }
  }
}
```

Restart Claude Desktop; the seven tools appear in the tool picker.

## Other MCP clients

Any MCP client that supports stdio servers can be pointed at:

```text
command: python
args: /absolute/path/to/mcp/fleet_server.py
```

No credentials, tokens or environment variables are required. The only network
call is the read-only backend health check, which sends the
`jahid-fleet-mcp/1.0` user agent the worker expects.

## Safety

- No tool mutates the registry or the machine.
- `fleet.get` on an unknown id returns an error, never a guess.
- `backend.status` failures are reported as tool errors, never raised.
- The owner's explicit YES gate remains the only way to execute consequential actions.