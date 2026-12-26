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
MAX_BODY_BYTES = 64 * 1024


def _strict_bool(value, name: str) -> bool:
    """Return a JSON boolean or raise; never coerce strings/numbers."""
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be a JSON boolean")
    return value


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
            verify_log = False
            if "?" in self.path:
                query = self.path.split("?", 1)[1]
                for item in query.split("&"):
                    if item == "verify=1":
                        verify_log = True
                    elif item.startswith("limit="):
                        try:
                            limit = max(1, min(200, int(item.split("=", 1)[1])))
                        except ValueError:
                            pass
            if verify_log:
                ok, message = audit.verify()
                payload = {
                    "entries": audit.recent(limit=limit) if ok else [],
                    "ok": ok,
                    "message": message,
                }
            else:
                payload = {"entries": audit.recent(limit=limit)}
            self._send(200, payload)
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send(400, {"error": "invalid Content-Length"})
            return
        if length < 0 or length > MAX_BODY_BYTES:
            self._send(413, {"error": "request body too large"})
            return
        content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            self._send(415, {"error": "Content-Type must be application/json"})
            return
        port = self.server.server_address[1] if hasattr(self.server, "server_address") else PORT
        host = self.headers.get("Host", "")
        if host not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
            self._send(421, {"error": "unsupported Host"})
            return
        origin = self.headers.get("Origin")
        if origin and origin not in {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}:
            self._send(403, {"error": "cross-origin request rejected"})
            return
        try:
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
            try:
                execute = _strict_bool(payload.get("execute", False), "execute")
                approve = _strict_bool(payload.get("yes", False), "yes")
            except ValueError as exc:
                self._send(400, {"error": str(exc)})
                return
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