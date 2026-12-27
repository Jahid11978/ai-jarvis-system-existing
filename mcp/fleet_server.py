#!/usr/bin/env python3
"""jahid-fleet MCP server (stdio, JSON-RPC 2.0).

Read-only: serves fleet.json and one health check. No tool starts, stops,
edits, or deploys anything; the owner's explicit YES gate stays intact.
"""

import importlib.util
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_SPEC = importlib.util.spec_from_file_location("ai_jarvis_core", ROOT / "ai-jarvis.py")
_CORE = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = _CORE
_SPEC.loader.exec_module(_CORE)
EXECUTORS = _CORE.executors.EXECUTORS

FLEET = ROOT / "registry" / "fleet.json"
BACKEND = "https://jahids-jarvis-api.mdjahid11978.workers.dev/status"
PROTOCOL_VERSION = "2024-11-05"
USER_AGENT = "jahid-fleet-mcp/1.0"

TOOLS = [
    {
        "name": "fleet.list",
        "description": "List counts and every agent, skill, and tool in the registry.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "fleet.get",
        "description": "Get one agent, skill, or tool by id.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string"}},
            "required": ["id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "backend.status",
        "description": "Read the live backend status endpoint. Read-only.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "registry.search",
        "description": "Search agents, skills, or tools by id, name, category, or status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "collection": {
                    "type": "string",
                    "enum": ["agents", "skills", "tools"],
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 200},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "activity.log",
        "description": "Read recent audit entries and report hash-chain verification.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 200}},
            "additionalProperties": False,
        },
    },
    {
        "name": "audit.verify",
        "description": "Verify the audit hash chain. Read-only.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "plan.preview",
        "description": "Build a plan without executing it. Read-only.",
        "inputSchema": {
            "type": "object",
            "properties": {"goal": {"type": "string"}},
            "required": ["goal"],
            "additionalProperties": False,
        },
    },
]


def load_fleet():
    with FLEET.open(encoding="utf-8") as fh:
        return json.load(fh)


def result(content):
    return {"content": [{"type": "text", "text": json.dumps(content, indent=2)}]}


def error(request_id, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def compact_agents(agents):
    return [
        {k: a[k] for k in ("id", "name", "role", "status", "live_status", "requires_yes") if k in a}
        for a in agents
    ]


def handle_list(fleet):
    return result(
        {
            "counts": fleet["counts"],
            "agents": compact_agents(fleet["agents"]),
            "skills": [
                {k: s[k] for k in ("id", "name", "category", "status") if k in s}
                for s in fleet["skills"]
            ],
            "tools": [
                {k: t[k] for k in ("id", "name", "category", "status") if k in t}
                for t in fleet["tools"]
            ],
        }
    )


def handle_get(fleet, wanted):
    for collection in ("agents", "skills", "tools"):
        for item in fleet[collection]:
            if item.get("id") == wanted:
                return result(item)
    return {
        "content": [{"type": "text", "text": f"No agent, skill, or tool with id '{wanted}'."}],
        "isError": True,
    }


def handle_backend():
    try:
        request = urllib.request.Request(
            BACKEND,
            headers={
                "Accept": "application/json",
                # The worker rejects the default Python-urllib user agent.
                "User-Agent": USER_AGENT,
            },
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return result({"ok": True, "status_code": response.status, "body": payload})
    except Exception as exc:  # noqa: BLE001 - report, never crash the server
        return {"content": [{"type": "text", "text": f"Backend check failed: {exc}"}], "isError": True}


def handle_registry_search(arguments):
    args = arguments or {}
    return result(
        EXECUTORS["registry_search"](
            load_fleet(),
            query=args.get("query", ""),
            collection=args.get("collection", "tools"),
            limit=args.get("limit", 20),
        )
    )


def handle_activity_log(arguments):
    args = arguments or {}
    return result(EXECUTORS["activity_log"](load_fleet(), limit=args.get("limit", 20)))


def handle_audit_verify(arguments):
    return result(EXECUTORS["audit_verify"](load_fleet()))


def handle_plan_preview(arguments):
    args = arguments or {}
    return result(EXECUTORS["plan_preview"](load_fleet(), goal=args.get("goal", "")))


def handle_call(name, arguments):
    if name == "fleet.list":
        return handle_list(load_fleet())
    if name == "fleet.get":
        return handle_get(load_fleet(), (arguments or {}).get("id", ""))
    if name == "backend.status":
        return handle_backend()
    if name == "registry.search":
        return handle_registry_search(arguments)
    if name == "activity.log":
        return handle_activity_log(arguments)
    if name == "audit.verify":
        return handle_audit_verify(arguments)
    if name == "plan.preview":
        return handle_plan_preview(arguments)
    return {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True}


def send(payload):
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            send(error(None, -32700, "Parse error"))
            continue
        if not isinstance(request, dict):
            send(error(None, -32600, "Invalid Request: expected a JSON object"))
            continue
        if "method" not in request:
            send(error(request.get("id"), -32600, "Invalid Request: missing method"))
            continue

        method = request["method"]
        request_id = request.get("id")
        is_notification = "id" not in request
        params = request.get("params", {})
        if params is None:
            params = {}
        if not isinstance(params, dict):
            if is_notification:
                continue
            send(error(request_id, -32600, "Invalid Request: params must be an object"))
            continue
        if is_notification:
            # Notifications must not receive responses; ignore known/no-op notifications.
            continue

        try:
            if method == "initialize":
                send(
                    {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "result": {
                            "protocolVersion": PROTOCOL_VERSION,
                            "capabilities": {"tools": {}},
                            "serverInfo": {"name": "jahid-fleet", "version": "1.1.0"},
                        },
                    }
                )
            elif method == "tools/list":
                send({"jsonrpc": "2.0", "id": request_id, "result": {"tools": TOOLS}})
            elif method == "tools/call":
                name = params.get("name")
                if not isinstance(name, str) or not name:
                    send(error(request_id, -32602, "Invalid Params: tools/call requires a string name"))
                    continue
                arguments = params.get("arguments", {})
                if arguments is None:
                    arguments = {}
                if not isinstance(arguments, dict):
                    send(error(request_id, -32602, "Invalid Params: arguments must be an object"))
                    continue
                send(
                    {
                        "jsonrpc": "2.0",
                        "id": request_id,
                        "result": handle_call(name, arguments),
                    }
                )
            else:
                send(error(request_id, -32601, f"Method not found: {method}"))
        except Exception as exc:  # noqa: BLE001 - contain one bad request, keep the server alive
            send(error(request_id, -32603, f"Internal error: {exc}"))


if __name__ == "__main__":
    main()