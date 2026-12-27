#!/usr/bin/env python3
"""Smoke test the read-only MCP server over stdio JSON-RPC 2.0.

Sends 17 request/behaviour checks: initialize, tools/list, fleet.list, fleet.get (found),
fleet.get (missing), unknown tool, unknown method, backend.status, registry.search,
activity.log, audit.verify, plan.preview, invalid JSON, missing method, non-object
params, tools/call without a name, and non-object arguments. Exits 0 when all
protocol behaviours are correct; the backend check is reported separately
because the live service may be offline.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "ai-jarvis.py"
ARGS = ["mcp"]


class Client:
    def __init__(self) -> None:
        self.proc = subprocess.Popen(
            [sys.executable, str(SERVER), *ARGS],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )

    def call(self, method: str, params: dict | None = None, request_id: int = 1) -> dict:
        request: dict = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            request["params"] = params
        return self.send_raw(json.dumps(request))

    def send_raw(self, line: str) -> dict:
        self.proc.stdin.write(line + "\n")
        self.proc.stdin.flush()
        response_line = self.proc.stdout.readline()
        if not response_line:
            stderr = self.proc.stderr.read()
            raise RuntimeError(f"server closed the stream: {stderr[:400]}")
        return json.loads(response_line)

    def notify(self, method: str, params: dict | None = None) -> None:
        request: dict = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            request["params"] = params
        self.proc.stdin.write(json.dumps(request) + "\n")
        self.proc.stdin.flush()

    def close(self) -> None:
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def is_error(response: dict) -> bool:
    return bool(response.get("result", {}).get("isError"))


def main() -> int:
    failures: list[str] = []
    client = Client()
    try:
        initialized = client.call(
            "initialize",
            {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "smoke", "version": "1.0"}},
            1,
        )
        server = initialized.get("result", {}).get("serverInfo", {})
        if initialized.get("error") or server.get("name") != "jahid-fleet":
            failures.append("initialize did not return the jahid-fleet server")

        client.notify("notifications/initialized")

        tools = client.call("tools/list", {}, 2)
        names = [tool["name"] for tool in tools.get("result", {}).get("tools", [])]
        if names != [
            "fleet.list",
            "fleet.get",
            "backend.status",
            "registry.search",
            "activity.log",
            "audit.verify",
            "plan.preview",
        ]:
            failures.append(f"tools/list returned {names}")

        listed = client.call("tools/call", {"name": "fleet.list", "arguments": {}}, 3)
        payload = json.loads(listed["result"]["content"][0]["text"])
        lengths = (len(payload.get("agents", [])), len(payload.get("skills", [])), len(payload.get("tools", [])))
        if lengths != (20, 27, 28):
            failures.append(f"fleet.list array lengths are {lengths}, expected (20, 27, 28)")
        counts = payload.get("counts", {})
        if (counts.get("agents_listed"), counts.get("skills_live"), counts.get("tools_ready")) != (20, 27, 28):
            failures.append(f"fleet.list counts are wrong: {counts}")

        got = client.call("tools/call", {"name": "fleet.get", "arguments": {"id": "SK-01"}}, 4)
        got_payload = json.loads(got["result"]["content"][0]["text"]) if not is_error(got) else {}
        if is_error(got) or got_payload.get("id") != "SK-01":
            failures.append("fleet.get SK-01 did not return the record")

        missing = client.call("tools/call", {"name": "fleet.get", "arguments": {"id": "NOPE"}}, 5)
        if not is_error(missing):
            failures.append("fleet.get NOPE should be an error")

        unknown_tool = client.call("tools/call", {"name": "nope", "arguments": {}}, 6)
        if not is_error(unknown_tool):
            failures.append("unknown tool should be an error")

        unknown_method = client.call("no/such/method", {}, 7)
        if unknown_method.get("error", {}).get("code") != -32601:
            failures.append("unknown method should return -32601")

        backend = client.call("tools/call", {"name": "backend.status", "arguments": {}}, 8)
        if is_error(backend):
            print("NOTE: backend.status returned an error (the live backend may be offline):")
            print(" ", backend["result"]["content"][0]["text"][:200])
        else:
            print("backend.status: OK")

        search = client.call(
            "tools/call",
            {
                "name": "registry.search",
                "arguments": {"query": "file reader", "collection": "tools"},
            },
            9,
        )
        search_payload = json.loads(search["result"]["content"][0]["text"])
        if (
            not search_payload.get("ok")
            or search_payload.get("count", 0) < 1
            or search_payload["results"][0]["id"] != "TL-11"
        ):
            failures.append("registry.search did not find TL-11")

        activity = client.call(
            "tools/call", {"name": "activity.log", "arguments": {"limit": 5}}, 10
        )
        activity_payload = json.loads(activity["result"]["content"][0]["text"])
        if activity_payload.get("kind") != "activity_log" or "entries" not in activity_payload:
            failures.append("activity.log did not return entries")

        verify = client.call("tools/call", {"name": "audit.verify", "arguments": {}}, 11)
        verify_payload = json.loads(verify["result"]["content"][0]["text"])
        if "ok" not in verify_payload or "message" not in verify_payload:
            failures.append("audit.verify did not return ok/message")

        preview = client.call(
            "tools/call",
            {"name": "plan.preview", "arguments": {"goal": "check registry"}},
            12,
        )
        preview_payload = json.loads(preview["result"]["content"][0]["text"])
        if (
            not preview_payload.get("ok")
            or len(preview_payload.get("plan", {}).get("steps", [])) != 3
        ):
            failures.append("plan.preview did not return a 3-step plan")

        bad_json = client.send_raw("this is not json")
        if bad_json.get("error", {}).get("code") != -32700:
            failures.append("invalid JSON should return -32700")

        missing_method = client.send_raw(json.dumps({"jsonrpc": "2.0", "id": 100}))
        if missing_method.get("error", {}).get("code") != -32600:
            failures.append("missing method should return -32600")

        non_object_params = client.send_raw(
            json.dumps({"jsonrpc": "2.0", "id": 101, "method": "tools/list", "params": []})
        )
        if non_object_params.get("error", {}).get("code") != -32600:
            failures.append("non-object params should return -32600")

        missing_name = client.send_raw(
            json.dumps({"jsonrpc": "2.0", "id": 102, "method": "tools/call", "params": {}})
        )
        if missing_name.get("error", {}).get("code") != -32602:
            failures.append("tools/call without a name should return -32602")

        bad_arguments = client.send_raw(
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 103,
                    "method": "tools/call",
                    "params": {"name": "fleet.list", "arguments": []},
                }
            )
        )
        if bad_arguments.get("error", {}).get("code") != -32602:
            failures.append("non-object arguments should return -32602")
    except Exception as exc:  # noqa: BLE001 - report any client/protocol failure
        failures.append(f"exception: {exc}")
    finally:
        client.close()

    if failures:
        print("SMOKE MCP: FAIL")
        for failure in failures:
            print(f"  - {failure}")
        return 1

    print("SMOKE MCP: PASS (17/17 JSON-RPC behaviours; backend reported separately)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())