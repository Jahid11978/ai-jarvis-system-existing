"""Local HTTP API for the system (loopback only)."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Optional

from . import audit, engine, planner
from .registry import load_fleet

FLEET = load_fleet()
HOST = "127.0.0.1"
PORT = 8765


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - http.server API
        if self.path == "/status":
            self._send(
                200,
                {
                    "counts": FLEET["counts"],
                    "agents": len(FLEET["agents"]),
                    "skills": len(FLEET["skills"]),
                    "tools": len(FLEET["tools"]),
                },
            )
        elif self.path.startswith("/audit"):
            limit = 20
            if "?" in self.path:
                query = self.path.split("?", 1)[1]
                for item in query.split("&"):
                    if item.startswith("limit="):
                        try:
                            limit = max(1, min(200, int(item.split("=", 1)[1])))
                        except ValueError:
                            pass
            self._send(200, {"entries": audit.recent(limit=limit)})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
        except (json.JSONDecodeError, ValueError):
            self._send(400, {"error": "invalid JSON body"})
            return

        goal = payload.get("goal")
        if not isinstance(goal, str) or not goal.strip():
            self._send(400, {"error": "goal is required"})
            return

        if self.path == "/plan":
            self._send(200, planner.build_plan(FLEET, goal))
            return

        if self.path == "/run":
            execute = bool(payload.get("execute", False))
            approve = bool(payload.get("yes", False))
            results, run_status = engine.execute_plan(
                FLEET,
                planner.build_plan(FLEET, goal),
                execute=execute,
                approve=approve,
            )
            code = 200 if run_status in ("executed", "dry_run") else 403
            self._send(
                code,
                {
                    "goal": goal,
                    "run_status": run_status,
                    "results": [result.as_dict() for result in results],
                },
            )
            return

        self._send(404, {"error": "not found"})

    def log_message(self, fmt: str, *args) -> None:
        return


def serve(host: str = HOST, port: int = PORT) -> None:
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"system API on http://{host}:{port} (loopback only; no deploy)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    serve()