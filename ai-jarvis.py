#!/usr/bin/env python3
"""AI Jarvis single-file core (v3.3.0).

Registry -> plan -> policy -> read-only executors -> hash-changed audit.

This file consolidates system/{registry,planner,audit,executors,engine,api,cli}.py
so the core runs as one executable: python ai-jarvis.py ...
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import threading
import urllib.request
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional

VERSION = "3.3.0"
ROOT = Path(__file__).resolve().parent
FLEET_PATH = ROOT / "registry" / "fleet.json"
DEFAULT_AUDIT = ROOT / "state" / "audit.jsonl"


# ---------------------------------------------------------------- REGISTRY

"""Load the single fleet registry."""





class RegistryError(Exception):
    """Raised when the registry is missing, malformed or incomplete."""


def load_fleet(path: Path | str = FLEET_PATH) -> dict:
    path = Path(path)
    try:
        with path.open(encoding="utf-8") as handle:
            fleet = json.load(handle)
    except FileNotFoundError as exc:
        raise RegistryError(f"registry not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise RegistryError(f"registry is not valid JSON: {path}: {exc}") from exc

    if fleet.get("schema") != "jahid11978.fleet.v1":
        raise RegistryError("registry schema is not jahid11978.fleet.v1")
    for key in ("agents", "skills", "tools"):
        if not isinstance(fleet.get(key), list):
            raise RegistryError(f"registry.{key} must be a list")
    return fleet


def get_item(fleet: dict, item_id: str):
    for collection in ("agents", "skills", "tools"):
        for item in fleet[collection]:
            if item.get("id") == item_id:
                return item
    return None


def counts(fleet: dict) -> dict:
    return {
        "agents_listed": len(fleet["agents"]),
        "agents_live": sum(1 for a in fleet["agents"] if a.get("status") == "live"),
        "agents_planned": sum(1 for a in fleet["agents"] if a.get("status") == "planned"),
        "skills": len(fleet["skills"]),
        "tools": len(fleet["tools"]),
    }

# ---------------------------------------------------------------- PLANNER

"""Deterministic goal planning. No external calls and no side effects."""



CONSEQUENTIAL_WORDS = (
    "deploy",
    "release",
    "send",
    "post",
    "publish",
    "delete",
    "remove",
    "destroy",
    "write",
    "edit",
    "payment",
    "purchase",
    "buy",
    "shutdown",
    "restart",
    "upgrade",
    "migrate",
    "migration",
)
REGISTRY_WORDS = ("registry", "fleet", "agents", "skills", "tools")
BACKEND_WORDS = ("backend", "api", "health", "status", "endpoint", "server")
TOOL_EXECUTORS = {"TL-24": "backend.status"}

AGENT_KEYWORDS = {
    "backend": "core",
    "api": "core",
    "health": "core",
    "status": "core",
    "registry": "core",
    "server": "core",
    "research": "research",
    "search": "research",
    "code": "code",
    "github": "code",
    "deploy": "code",
    "release": "code",
    "monitor": "monitor",
    "monitoring": "monitor",
    "security": "security",
    "protect": "security",
    "memory": "memory",
    "voice": "voice",
}

SKILL_KEYWORDS = (
    ("orchestr", "SK-01"),
    ("research", "SK-02"),
    ("code", "SK-03"),
    ("monitor", "SK-04"),
    ("status", "SK-04"),
    ("backend", "SK-04"),
    ("memory", "SK-05"),
    ("security", "SK-06"),
    ("plan", "SK-07"),
    ("email", "SK-08"),
    ("calendar", "SK-09"),
    ("document", "SK-10"),
    ("task", "SK-11"),
    ("meeting", "SK-12"),
    ("contact", "SK-13"),
    ("note", "SK-14"),
    ("inbox", "SK-15"),
    ("file", "SK-16"),
    ("report", "SK-17"),
    ("design", "SK-18"),
    ("data entry", "SK-19"),
    ("follow", "SK-20"),
    ("storage", "SK-21"),
    ("voice", "SK-22"),
    ("chat", "SK-23"),
    ("reminder", "SK-24"),
    ("notification", "SK-25"),
    ("github bot", "SK-26"),
    ("form", "SK-27"),
)


def _pick_agent(fleet: dict, text: str):
    for keyword, agent_id in AGENT_KEYWORDS.items():
        if keyword in text:
            for agent in fleet["agents"]:
                if agent["id"] == agent_id:
                    return agent
    for agent in fleet["agents"]:
        if agent.get("status") == "live":
            return agent
    return fleet["agents"][0]


def _pick_skill(fleet: dict, text: str):
    by_id = {skill["id"]: skill for skill in fleet["skills"]}
    for keyword, skill_id in SKILL_KEYWORDS:
        if keyword in text and skill_id in by_id:
            skill = by_id[skill_id]
            blob = f"{skill.get('name', '')} {skill.get('category', '')}".lower()
            if keyword in blob:
                return skill
    return None


TOOL_KEYWORDS = (
    ("activity log", "TL-04", "activity_log"),
    ("audit log", "TL-04", "activity_log"),
    ("recent audit", "TL-04", "activity_log"),
    ("audit verify", "TL-04", "audit_verify"),
    ("verify audit", "TL-04", "audit_verify"),
    ("skill search", "TL-05", "registry_search"),
    ("search skills", "TL-05", "registry_search"),
    ("tool search", "TL-06", "registry_search"),
    ("search tools", "TL-06", "registry_search"),
    ("plan preview", "TL-26", "plan_preview"),
    ("preview plan", "TL-26", "plan_preview"),
    ("what would", "TL-26", "plan_preview"),
)


def _pick_tool(fleet: dict, text: str):
    for phrase, tool_id, executor_name in TOOL_KEYWORDS:
        if phrase in text:
            tool = next((item for item in fleet["tools"] if item["id"] == tool_id), None)
            if tool is not None:
                return tool, executor_name
    if any(word in text for word in BACKEND_WORDS):
        for tool in fleet["tools"]:
            blob = f"{tool.get('name', '')} {tool.get('category', '')}".lower()
            if any(word in blob for word in BACKEND_WORDS):
                return tool, "backend.status"
    return None, None


def _search_input(text: str) -> dict:
    collection = "tools"
    if "agent" in text:
        collection = "agents"
    elif "skill" in text:
        collection = "skills"
    query = text
    for marker in (
        "search tools for",
        "search skills for",
        "search agents for",
        "tool search for",
        "skill search for",
        "agent search for",
    ):
        if marker in text:
            query = text.split(marker, 1)[1].strip()
            break
    return {"query": query, "collection": collection, "limit": 20}


def _preview_goal(text: str) -> str:
    for marker in ("preview plan for", "preview plan:"):
        if marker in text:
            return text.split(marker, 1)[1].strip()
    if "what would" in text:
        return text.split("what would", 1)[1].replace(" do", "").strip()
    return text


def _tool_input(tool_id: str | None, executor: str | None, text: str, goal: str) -> dict:
    if executor == "registry_search":
        return _search_input(text)
    if executor == "activity_log":
        return {"limit": 20}
    if executor == "audit_verify":
        return {}
    if executor == "plan_preview":
        return {"goal": _preview_goal(goal)}
    return {}


def build_plan(fleet: dict, goal: str) -> dict:
    """Build a three-step plan: recon, act, verify."""
    text = goal.lower()
    consequential = any(word in text for word in CONSEQUENTIAL_WORDS)

    agent = _pick_agent(fleet, text)
    if agent.get("requires_yes"):
        consequential = True

    skill = _pick_skill(fleet, text)
    tool, tool_executor = _pick_tool(fleet, text)

    if tool is not None:
        action_executor = tool_executor or TOOL_EXECUTORS.get(tool["id"], tool["id"])
    elif any(word in text for word in REGISTRY_WORDS):
        action_executor = "registry.counts"
    else:
        action_executor = None

    skill_id = skill["id"] if skill else None
    return {
        "run_id": uuid.uuid4().hex[:12],
        "goal": goal,
        "created": datetime.now(timezone.utc).isoformat(),
        "risk": "consequential" if consequential else "read",
        "requires_yes": consequential,
        "steps": [
            {
                "id": "step-1",
                "phase": "recon",
                "action": "read",
                "agent": agent["id"],
                "skill": skill_id,
                "tool": None,
                "executor": "registry.counts",
                "description": f"Read the local registry counts before acting on: {goal}",
            },
            {
                "id": "step-2",
                "phase": "act",
                "action": "consequential" if consequential else "read",
                "agent": agent["id"],
                "skill": skill_id,
                "tool": tool["id"] if tool else None,
                "executor": action_executor,
                "input": _tool_input(tool["id"] if tool else None, action_executor, text, goal) if tool else {},
                "description": f"Act on: {goal}",
            },
            {
                "id": "step-3",
                "phase": "verify",
                "action": "read",
                "agent": agent["id"],
                "skill": skill_id,
                "tool": None,
                "executor": "registry.counts",
                "description": "Verify the result against the registry",
            },
        ],
    }

# ---------------------------------------------------------------- AUDIT

"""Append-only, hash-changed audit log."""




# Process-local lock for the read-last-hash + append critical section. It
# serializes appends inside one process (the threaded API and CLI workers); it
# does not replace OS file locking for multi-process writers.
_APPEND_LOCK = threading.Lock()


def _canonical(entry: dict) -> str:
    return json.dumps(entry, sort_keys=True, separators=(",", ":"))


def _last_hash(path: Path) -> str:
    if not path.exists():
        return "0" * 64
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines:
        return "0" * 64
    try:
        return json.loads(lines[-1])["hash"]
    except (json.JSONDecodeError, KeyError):
        return "0" * 64


def append(event: dict, path: Path | str | None = None) -> dict:
    target = Path(path) if path else DEFAULT_AUDIT
    with _APPEND_LOCK:
        target.parent.mkdir(parents=True, exist_ok=True)
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "prev": _last_hash(target),
        }
        entry["hash"] = hashlib.sha256(_canonical(entry).encode("utf-8")).hexdigest()
        with target.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")
        return entry


def recent(path: Path | str | None = None, limit: int = 20) -> list[dict]:
    target = Path(path) if path else DEFAULT_AUDIT
    if not target.exists():
        return []
    entries = [
        json.loads(line)
        for line in target.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return entries[-limit:]


def verify(
    path: Path | str | None = None,
    *,
    require_entries: bool = True,
) -> tuple[bool, str]:
    """Verify the hash chain.

    By default a missing or empty log is a failure, not a pass. Pass
    require_entries=False only for callers that intentionally treat "no log yet"
    as acceptable.
    """
    target = Path(path) if path else DEFAULT_AUDIT
    if not target.exists():
        return (False, "audit log does not exist") if require_entries else (True, "audit log does not exist yet")
    entries = [line for line in target.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not entries:
        return (False, "audit log is empty") if require_entries else (True, "ok (empty)")
    expected_prev = "0" * 64
    for number, line in enumerate(entries, start=1):
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            return False, f"line {number} is not valid JSON"
        if entry.get("prev") != expected_prev:
            return False, f"line {number} breaks the hash chain"
        stored = entry.get("hash")
        body = {key: value for key, value in entry.items() if key != "hash"}
        calculated = hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()
        if stored != calculated:
            return False, f"line {number} hash mismatch"
        expected_prev = stored
    return True, f"ok ({number} entries)"


def count(path: Path | str | None = None) -> int:
    target = Path(path) if path else DEFAULT_AUDIT
    if not target.exists():
        return 0
    return sum(1 for line in target.read_text(encoding="utf-8").splitlines() if line.strip())

# ---------------------------------------------------------------- EXECUTORS

"""Read-only executors.

There is intentionally no executor for consequential actions. If a plan needs
one, the engine blocks it rather than guessing.
"""




BACKEND = "https://jahids-jarvis-api.mdjahid11978.workers.dev/status"
USER_AGENT = "jahid-system-readonly/1.0"


def registry_counts(fleet: dict, audit_path=None, **kwargs) -> dict:
    return {"ok": True, "kind": "registry.counts", "counts": fleet["counts"]}


def backend_status(audit_path=None, **kwargs) -> dict:
    request = urllib.request.Request(
        BACKEND,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return {
        "ok": True,
        "kind": "backend.status",
        "status_code": response.status,
        "agents": len(payload.get("agents", [])),
        "body": payload,
    }


def _clean_limit(value, default=20, maximum=200) -> int:
    try:
        limit = int(value)
    except (TypeError, ValueError):
        return default
    return max(1, min(maximum, limit))


def registry_search(fleet, audit_path=None, query="", collection="tools", limit=20, **kwargs):
    """Read-only search over one registry collection."""
    if collection not in ("agents", "skills", "tools"):
        return {
            "ok": False,
            "kind": "registry_search",
            "error": "collection must be agents, skills, or tools",
        }
    limit = _clean_limit(limit)
    rows = fleet.get(collection, [])
    needle = str(query or "").strip().lower()
    matches = []
    for row in rows:
        blob = " ".join(
            str(row.get(key, "")) for key in ("id", "name", "category", "status")
        ).lower()
        if not needle or needle in blob:
            matches.append(row)
    return {
        "ok": True,
        "kind": "registry_search",
        "collection": collection,
        "query": str(query or ""),
        "count": len(matches[:limit]),
        "results": matches[:limit],
    }


def activity_log(fleet, audit_path=None, limit=20, **kwargs):
    """Read recent audit entries and fail closed if the chain does not verify."""
    path = Path(audit_path) if audit_path else audit.DEFAULT_AUDIT
    ok, message = audit.verify(path)
    if not ok:
        return {
            "ok": False,
            "kind": "activity_log",
            "verified": False,
            "verify_message": message,
            "count": 0,
            "entries": [],
        }
    entries = audit.recent(path, limit=_clean_limit(limit))
    return {
        "ok": True,
        "kind": "activity_log",
        "verified": True,
        "verify_message": message,
        "count": len(entries),
        "entries": entries,
    }


FILE_MAX_BYTES = 262144
FILE_ALLOWED_SUFFIXES = frozenset({
    ".json", ".md", ".txt", ".py", ".ts", ".tsx", ".html", ".css",
    ".yml", ".yaml", ".csv", ".ini", ".cfg",
})
FILE_DENIED_PARTS = frozenset({
    ".git", "node_modules", "dist", "build", "__pycache__", ".venv", "venv",
})
SECRET_MARKERS = (
    ".env", "id_rsa", "id_ed25519", "credentials", "secret", "password", "token",
)


def file_reader(fleet, audit_path=None, path="", allowlist=None, max_bytes=FILE_MAX_BYTES, **kwargs):
    """Read an allowlisted text file inside the project; read-only and bounded."""
    raw = str(path or kwargs.get("file") or "").strip()
    if not raw:
        return {"ok": False, "kind": "file_reader", "error": "path is required"}
    try:
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = ROOT / candidate
        resolved = candidate.resolve(strict=False)
    except (OSError, ValueError) as exc:
        return {"ok": False, "kind": "file_reader", "error": f"invalid path: {exc}"}

    try:
        resolved.relative_to(ROOT)
    except ValueError:
        return {"ok": False, "kind": "file_reader", "error": "path is outside the project"}

    if allowlist is not None:
        if not isinstance(allowlist, list) or not allowlist:
            return {"ok": False, "kind": "file_reader", "error": "allowlist must be a non-empty array"}
        roots = []
        for item in allowlist:
            try:
                root = Path(str(item))
                if not root.is_absolute():
                    root = ROOT / root
                roots.append(root.resolve(strict=False))
            except (OSError, ValueError):
                return {"ok": False, "kind": "file_reader", "error": "invalid allowlist entry"}
        if not any(resolved == root or root in resolved.parents for root in roots):
            return {"ok": False, "kind": "file_reader", "error": "path is outside the allowlist"}

    name = resolved.name.lower()
    if name.startswith(".env") or any(marker in name for marker in SECRET_MARKERS):
        return {"ok": False, "kind": "file_reader", "error": "refusing secret-looking file"}
    if resolved.suffix.lower() not in FILE_ALLOWED_SUFFIXES:
        return {"ok": False, "kind": "file_reader", "error": "file type not allowed"}
    if any(part in FILE_DENIED_PARTS for part in resolved.relative_to(ROOT).parts):
        return {"ok": False, "kind": "file_reader", "error": "directory not allowed"}
    if not resolved.is_file():
        return {"ok": False, "kind": "file_reader", "error": "not a file"}

    try:
        data = resolved.read_bytes()
    except OSError as exc:
        return {"ok": False, "kind": "file_reader", "error": f"read failed: {exc}"}
    if b"\x00" in data[:1024]:
        return {"ok": False, "kind": "file_reader", "error": "binary file not allowed"}

    truncated = len(data) > max_bytes
    data = data[:max_bytes]
    return {
        "ok": True,
        "kind": "file_reader",
        "path": resolved.relative_to(ROOT).as_posix(),
        "bytes_read": len(data),
        "truncated": truncated,
        "text": data.decode("utf-8", errors="replace"),
    }


def _project_database(raw: str) -> Path | None:
    try:
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = ROOT / candidate
        resolved = candidate.resolve(strict=False)
        resolved.relative_to(ROOT)
    except (OSError, ValueError):
        return None
    if resolved.suffix.lower() not in {".db", ".sqlite", ".sqlite3"}:
        return None
    if not resolved.is_file():
        return None
    return resolved


def db_query(fleet, audit_path=None, database="", sql="", limit=100, **kwargs):
    """Run one read-only SELECT/WITH query against a project SQLite file."""
    database = str(database or "").strip()
    query = str(sql or "").strip()
    if not database:
        return {"ok": False, "kind": "db_query", "error": "database is required"}
    if not query:
        return {"ok": False, "kind": "db_query", "error": "sql is required"}
    path = _project_database(database)
    if path is None:
        return {"ok": False, "kind": "db_query", "error": "database must be a project .db/.sqlite/.sqlite3 file"}
    if ";" in query:
        return {"ok": False, "kind": "db_query", "error": "one statement per query"}
    first = query.lstrip().split(None, 1)[0].lower() if query.lstrip() else ""
    if first not in {"select", "with"}:
        return {"ok": False, "kind": "db_query", "error": "only SELECT/WITH queries are allowed"}
    try:
        limit = max(1, min(500, int(limit)))
    except (TypeError, ValueError):
        return {"ok": False, "kind": "db_query", "error": "limit must be an integer"}

    connection = None
    try:
        connection = sqlite3.connect(str(path))
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only = ON")
        cursor = connection.execute(query)
        rows = cursor.fetchmany(limit + 1)
        columns = [item[0] for item in cursor.description] if cursor.description else []
        truncated = len(rows) > limit
        rows = rows[:limit]
        return {
            "ok": True,
            "kind": "db_query",
            "database": path.relative_to(ROOT).as_posix(),
            "columns": columns,
            "rows": [dict(row) for row in rows],
            "row_count": len(rows),
            "truncated": truncated,
        }
    except sqlite3.Error as exc:
        return {"ok": False, "kind": "db_query", "error": f"query failed: {exc}"}
    finally:
        if connection is not None:
            connection.close()


def mcp_status(fleet, audit_path=None, method="", **kwargs):
    """List the read-only MCP surface; no network or write calls."""
    methods = list(fleet.get("mcp", {}).get("tools", []))
    if method:
        needle = str(method).strip().lower()
        methods = [item for item in methods if needle in str(item).lower()]
    return {
        "ok": True,
        "kind": "mcp_status",
        "read_only": True,
        "count": len(methods),
        "methods": methods,
    }


def audit_verify(fleet, audit_path=None, **kwargs):
    """Verify the audit hash chain."""
    path = Path(audit_path) if audit_path else audit.DEFAULT_AUDIT
    ok, message = audit.verify(path)
    return {"ok": ok, "kind": "audit_verify", "message": message}


def plan_preview(fleet, audit_path=None, goal="", **kwargs):
    """Build a plan without executing it."""
    if not isinstance(goal, str) or not goal.strip():
        return {"ok": False, "kind": "plan_preview", "error": "goal is required"}
    return {"ok": True, "kind": "plan_preview", "plan": planner.build_plan(fleet, goal)}


EXECUTORS = {
    "registry.counts": registry_counts,
    "backend.status": backend_status,
    "registry_search": registry_search,
    "activity_log": activity_log,
    "file_reader": file_reader,
    "db_query": db_query,
    "mcp_status": mcp_status,
    "audit_verify": audit_verify,
    "plan_preview": plan_preview,
}

# ---------------------------------------------------------------- ENGINE

"""Execute plans with a fail-closed policy and a hash-changed audit log."""




READ_ONLY_EXECUTORS = frozenset(
    {
        "registry.counts",
        "backend.status",
        "registry_search",
        "activity_log",
        "file_reader",
        "db_query",
        "mcp_status",
        "audit_verify",
        "plan_preview",
    }
)


@dataclass
class StepResult:
    step_id: str
    phase: str
    action: str
    status: str
    detail: str

    def as_dict(self) -> dict:
        return {
            "step_id": self.step_id,
            "phase": self.phase,
            "action": self.action,
            "status": self.status,
            "detail": self.detail,
        }


def _plan_hash(plan: dict) -> str:
    raw = json.dumps(plan, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _run_executor(
    name: str,
    fleet: dict,
    audit_path=None,
    input_data: dict | None = None,
):
    executor = executors.EXECUTORS.get(name)
    if executor is None:
        return None, f"no executor registered for {name}"
    try:
        return executor(fleet, audit_path=audit_path, **(input_data or {})), None
    except Exception as exc:  # noqa: BLE001 - a failed executor is a blocked step
        return None, f"executor failed: {exc}"


def _strict_bool(value: object, name: str) -> bool:
    """Return a JSON boolean or raise; never coerce strings/numbers."""
    if not isinstance(value, bool):
        raise ValueError(f"{name} must be a boolean")
    return value


def execute_plan(
    fleet: dict,
    plan: dict,
    *,
    execute: bool = False,
    approve: bool = False,
    audit_path: Optional[Path | str] = None,
) -> tuple[list[StepResult], str]:
    """Return (results, run_status).

    run_status is one of: dry_run, executed, needs_yes, blocked.
    Nothing is executed unless execute=True, and a consequential step needs
    approve=True. Even then it only runs if an executor exists.
    """
    # Fail closed: the YES gate must not be satisfiable by truthy non-booleans.
    execute = _strict_bool(execute, "execute")
    approve = _strict_bool(approve, "approve")
    results: list[StepResult] = []

    if not execute:
        for step in plan["steps"]:
            results.append(
                StepResult(step["id"], step["phase"], step["action"], "planned", "dry run: not executed")
            )
        audit.append(
            {
                "run_id": plan["run_id"],
                "goal": plan["goal"],
                "mode": "dry_run",
                "risk": plan["risk"],
                "plan_hash": _plan_hash(plan),
                "steps": len(plan["steps"]),
            },
            audit_path,
        )
        return results, "dry_run"

    for step in plan["steps"]:
        if step["action"] == "consequential" and not approve:
            results.append(
                StepResult(
                    step["id"],
                    step["phase"],
                    step["action"],
                    "requires_yes",
                    "explicit YES required before this step",
                )
            )
            audit.append(
                {
                    "run_id": plan["run_id"],
                    "goal": plan["goal"],
                    "mode": "execute",
                    "status": "requires_yes",
                    "step": step["id"],
                    "phase": step["phase"],
                    "action": step["action"],
                    "plan_hash": _plan_hash(plan),
                },
                audit_path,
            )
            return results, "needs_yes"

        if not step.get("executor"):
            results.append(
                StepResult(
                    step["id"],
                    step["phase"],
                    step["action"],
                    "blocked",
                    "no executor registered for this step",
                )
            )
            audit.append(
                {
                    "run_id": plan["run_id"],
                    "goal": plan["goal"],
                    "mode": "execute",
                    "status": "blocked",
                    "reason": "no_executor",
                    "step": step["id"],
                    "phase": step["phase"],
                    "action": step["action"],
                    "plan_hash": _plan_hash(plan),
                },
                audit_path,
            )
            return results, "blocked"

        if step["action"] == "consequential" and step["executor"] in READ_ONLY_EXECUTORS:
            results.append(
                StepResult(
                    step["id"],
                    step["phase"],
                    step["action"],
                    "blocked",
                    "read-only executor cannot perform a consequential step",
                )
            )
            audit.append(
                {
                    "run_id": plan["run_id"],
                    "goal": plan["goal"],
                    "mode": "execute",
                    "status": "blocked",
                    "reason": "executor_not_write_capable",
                    "step": step["id"],
                    "phase": step["phase"],
                    "action": step["action"],
                    "executor": step["executor"],
                    "plan_hash": _plan_hash(plan),
                },
                audit_path,
            )
            return results, "blocked"

        payload, error = _run_executor(
            step["executor"],
            fleet,
            audit_path=audit_path,
            input_data=step.get("input"),
        )
        if error:
            results.append(
                StepResult(step["id"], step["phase"], step["action"], "blocked", error)
            )
            audit.append(
                {
                    "run_id": plan["run_id"],
                    "goal": plan["goal"],
                    "mode": "execute",
                    "status": "blocked",
                    "reason": "executor_failed",
                    "step": step["id"],
                    "executor": step["executor"],
                    "plan_hash": _plan_hash(plan),
                },
                audit_path,
            )
            return results, "blocked"

        if isinstance(payload, dict) and payload.get("ok") is False:
            results.append(
                StepResult(step["id"], step["phase"], step["action"], "blocked", "executor reported failure")
            )
            audit.append(
                {
                    "run_id": plan["run_id"],
                    "goal": plan["goal"],
                    "mode": "execute",
                    "status": "blocked",
                    "reason": "executor_reported_failure",
                    "step": step["id"],
                    "phase": step["phase"],
                    "action": step["action"],
                    "executor": step["executor"],
                    "plan_hash": _plan_hash(plan),
                },
                audit_path,
            )
            return results, "blocked"

        if step["action"] == "consequential" and not (isinstance(payload, dict) and payload.get("ok") is True):
            results.append(
                StepResult(step["id"], step["phase"], step["action"], "blocked", "consequential executor did not report success")
            )
            audit.append(
                {
                    "run_id": plan["run_id"],
                    "goal": plan["goal"],
                    "mode": "execute",
                    "status": "blocked",
                    "reason": "executor_missing_success",
                    "step": step["id"],
                    "phase": step["phase"],
                    "action": step["action"],
                    "executor": step["executor"],
                    "plan_hash": _plan_hash(plan),
                },
                audit_path,
            )
            return results, "blocked"

        results.append(
            StepResult(
                step["id"],
                step["phase"],
                step["action"],
                "executed",
                json.dumps(payload, sort_keys=True)[:300],
            )
        )
        audit.append(
            {
                "run_id": plan["run_id"],
                "goal": plan["goal"],
                "mode": "execute",
                "status": "executed",
                "step": step["id"],
                "phase": step["phase"],
                "action": step["action"],
                "executor": step["executor"],
                "plan_hash": _plan_hash(plan),
            },
            audit_path,
        )

    audit.append(
        {
            "run_id": plan["run_id"],
            "goal": plan["goal"],
            "mode": "execute",
            "status": "executed",
            "steps": len(results),
            "plan_hash": _plan_hash(plan),
        },
        audit_path,
    )
    return results, "executed"

# ---------------------------------------------------------------- UI

UI_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI-Jarvis</title>
<style>
  :root { color-scheme: light dark; }
  body { font: 15px/1.45 system-ui, sans-serif; margin: 0; padding: 24px; }
  main { max-width: 900px; margin: 0 auto; }
  h1 { margin: 0 0 4px; }
  .muted { opacity: .7; }
  .card { border: 1px solid rgba(128,128,128,.35); border-radius: 12px; padding: 16px; margin: 16px 0; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 10px; }
  .stat { border: 1px solid rgba(128,128,128,.25); border-radius: 10px; padding: 10px; }
  .stat b { display: block; font-size: 1.4rem; }
  input, button { font: inherit; padding: 8px 10px; border-radius: 8px; border: 1px solid rgba(128,128,128,.4); }
  button { cursor: pointer; }
  pre { white-space: pre-wrap; word-break: break-word; background: rgba(128,128,128,.12); padding: 12px; border-radius: 10px; }
</style>
</head>
<body>
<main>
  <h1>AI-Jarvis</h1>
  <p class="muted">Read-only local core. Registry 20 agents (20 live / 0 planned) · 27 skills · 28 tools.</p>

  <section class="card">
    <b>Registry</b>
    <div class="grid" id="stats"></div>
  </section>

  <section class="card">
    <b>Plan / run</b>
    <form id="run-form">
      <input id="goal" placeholder="goal, e.g. check registry" size="42">
      <button type="submit">Plan</button>
      <button type="submit" id="run">Run read-only</button>
    </form>
    <pre id="out">No output yet.</pre>
  </section>

  <section class="card">
    <b>Audit</b>
    <pre id="audit">Loading...</pre>
  </section>
</main>
<script>
const out = document.getElementById("out");
const audit = document.getElementById("audit");
const stats = document.getElementById("stats");

async function json(url, options) {
  const response = await fetch(url, options);
  return { status: response.status, body: await response.json().catch(() => null) };
}

async function refresh() {
  const status = await json("/status");
  const counts = status.body?.counts || {};
  stats.innerHTML = "";
  for (const [label, value] of [
    ["Agents", counts.agents_listed ?? "—"],
    ["Live", counts.agents_live ?? "—"],
    ["Planned", counts.agents_planned ?? "—"],
    ["Skills", counts.skills_live ?? "—"],
    ["Tools", counts.tools_ready ?? "—"],
  ]) {
    const el = document.createElement("div");
    el.className = "stat";
    el.innerHTML = `<b>${value}</b>${label}`;
    stats.appendChild(el);
  }

  const auditResponse = await json("/audit?limit=5&verify=1");
  audit.textContent = JSON.stringify(auditResponse.body, null, 2);
}

document.getElementById("run-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const goal = document.getElementById("goal").value.trim();
  if (!goal) return;
  const runButton = event.submitter?.id === "run";
  const body = { goal, execute: runButton, yes: false };
  const response = await json("/run", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  out.textContent = JSON.stringify(response.body, null, 2);
  await refresh();
});

refresh();
</script>
</body>
</html>
"""

# ---------------------------------------------------------------- API

"""Local HTTP API for the system (loopback only)."""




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

    def _send_html(self, code: int, html: str) -> None:
        body = html.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - http.server API
        if self.path in ("/", "/ui"):
            self._send_html(200, UI_HTML)
            return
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


# ---------------------------------------------------------------- MCP

MCP_TOOLS = [
    {"name": "fleet.list", "description": "List counts and every agent, skill, and tool."},
    {"name": "fleet.get", "description": "Get one agent, skill, or tool by id."},
    {"name": "backend.status", "description": "Read the live backend status endpoint."},
    {"name": "registry.search", "description": "Search agents, skills, or tools."},
    {"name": "activity.log", "description": "Read recent audit entries and verify the hash chain."},
    {"name": "audit.verify", "description": "Verify the audit hash chain."},
    {"name": "plan.preview", "description": "Build a plan without executing it."},
]


def _mcp_result(content):
    return {"content": [{"type": "text", "text": json.dumps(content, indent=2)}]}


def _mcp_error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def _mcp_call(name, arguments):
    arguments = arguments or {}
    if name == "fleet.list":
        return _mcp_result(
            {
                "counts": FLEET["counts"],
                "agents": [
                    {k: a[k] for k in ("id", "name", "role", "status", "live_status", "requires_yes") if k in a}
                    for a in FLEET["agents"]
                ],
                "skills": [
                    {k: s[k] for k in ("id", "name", "category", "status") if k in s}
                    for s in FLEET["skills"]
                ],
                "tools": [
                    {k: t[k] for k in ("id", "name", "category", "status") if k in t}
                    for t in FLEET["tools"]
                ],
            }
        )
    if name == "fleet.get":
        wanted = arguments.get("id", "")
        for collection in ("agents", "skills", "tools"):
            for item in FLEET[collection]:
                if item.get("id") == wanted:
                    return _mcp_result(item)
        return {"content": [{"type": "text", "text": f"No agent, skill, or tool with id '{wanted}'."}], "isError": True}
    if name == "backend.status":
        try:
            request = urllib.request.Request(
                "https://jahids-jarvis-api.mdjahid11978.workers.dev/status",
                headers={"Accept": "application/json", "User-Agent": "jahid-fleet-mcp/1.0"},
            )
            with urllib.request.urlopen(request, timeout=10) as response:
                payload = json.loads(response.read().decode("utf-8"))
            return _mcp_result({"ok": True, "status_code": response.status, "body": payload})
        except Exception as exc:  # noqa: BLE001 - report, never crash the server
            return {"content": [{"type": "text", "text": f"Backend check failed: {exc}"}], "isError": True}
    if name == "registry.search":
        return _mcp_result(EXECUTORS["registry_search"](load_fleet(), query=arguments.get("query", ""), collection=arguments.get("collection", "tools"), limit=arguments.get("limit", 20)))
    if name == "activity.log":
        return _mcp_result(EXECUTORS["activity_log"](load_fleet(), limit=arguments.get("limit", 20)))
    if name == "audit.verify":
        return _mcp_result(EXECUTORS["audit_verify"](load_fleet()))
    if name == "plan.preview":
        return _mcp_result(EXECUTORS["plan_preview"](load_fleet(), goal=arguments.get("goal", "")))
    return {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True}


def mcp_main() -> int:
    """MCP stdio JSON-RPC 2.0 (read-only tools)."""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            print(json.dumps(_mcp_error(None, -32700, "Parse error")), flush=True)
            continue
        if not isinstance(request, dict) or "method" not in request:
            print(json.dumps(_mcp_error(None, -32600, "Invalid Request")), flush=True)
            continue
        method = request["method"]
        request_id = request.get("id")
        params = request.get("params", {})
        if params is None:
            params = {}
        if not isinstance(params, dict):
            if "id" in request:
                print(json.dumps(_mcp_error(request_id, -32600, "Invalid Request: params must be an object")), flush=True)
            continue
        if "id" not in request:
            # Notifications get no response.
            continue
        try:
            if method == "initialize":
                response = {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "jahid-fleet", "version": "1.1.0"},
                    },
                }
            elif method == "tools/list":
                response = {"jsonrpc": "2.0", "id": request_id, "result": {"tools": MCP_TOOLS}}
            elif method == "tools/call":
                name = params.get("name")
                arguments = params.get("arguments", {})
                if not isinstance(name, str) or not name:
                    response = _mcp_error(request_id, -32602, "Invalid Params: tools/call requires a string name")
                elif not isinstance(arguments, dict):
                    response = _mcp_error(request_id, -32602, "Invalid Params: arguments must be an object")
                else:
                    response = {"jsonrpc": "2.0", "id": request_id, "result": _mcp_call(name, arguments)}
            else:
                response = _mcp_error(request_id, -32601, f"Method not found: {method}")
            print(json.dumps(response), flush=True)
        except Exception as exc:  # noqa: BLE001 - contain one bad request
            print(json.dumps(_mcp_error(request_id, -32603, f"Internal error: {exc}")), flush=True)
    return 0


# ---------------------------------------------------------------- CLI

"""Command line interface for the jahid11978 system."""




EXIT_OK = 0
EXIT_ERROR = 1
EXIT_NEEDS_YES = 2
EXIT_BLOCKED = 3


def _print_plan(plan: dict) -> None:
    print(f"Plan {plan['run_id']} — {plan['goal']}")
    print(f"Risk: {plan['risk']}  (YES required: {plan['requires_yes']})")
    for step in plan["steps"]:
        print(
            f"  {step['id']} {step['phase']:8} {step['action']:14} "
            f"agent={step['agent']:8} tool={str(step['tool'] or '-'):16} "
            f"executor={step['executor'] or '-'}"
        )


def _print_results(results, run_status: str) -> None:
    print(f"Run: {run_status}")
    for result in results:
        print(f"  {result.step_id} {result.phase:8} {result.status:12} {result.detail}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="system", description="jahid11978 local agent system")
    sub = parser.add_subparsers(dest="command", required=True)

    status = sub.add_parser("status", help="show registry counts")
    status.add_argument("--live", action="store_true", help="also check the live backend")

    plan = sub.add_parser("plan", help="print a plan without executing")
    plan.add_argument("goal")

    run = sub.add_parser("run", help="plan and run a goal")
    run.add_argument("goal")
    run.add_argument("--execute", action="store_true", help="execute read-only steps (still gated)")
    run.add_argument("--yes", action="store_true", help="explicit YES for consequential steps")
    run.add_argument("--json", action="store_true", help="machine-readable output")

    audit_parser = sub.add_parser("audit", help="show recent audit entries")
    audit_parser.add_argument("--limit", type=int, default=20)

    sub.add_parser("serve", help="start the local HTTP API on 127.0.0.1:8765")
    sub.add_parser("mcp", help="run MCP stdio JSON-RPC (read-only tools)")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        fleet = load_fleet()
    except RegistryError as exc:
        print(f"registry error: {exc}", file=sys.stderr)
        return EXIT_ERROR

    if args.command == "status":
        counts = fleet["counts"]
        print(
            f"{counts['agents_listed']} agents "
            f"({counts['agents_live']} live / {counts['agents_planned']} planned), "
            f"{len(fleet['skills'])} skills, {len(fleet['tools'])} tools"
        )
        if args.live:
            try:
                payload = executors.backend_status()
                print(f"backend: HTTP {payload['status_code']}, {payload['agents']} agents reported")
            except Exception as exc:  # noqa: BLE001
                print(f"backend check failed: {exc}", file=sys.stderr)
                return EXIT_ERROR
        return EXIT_OK

    if args.command == "plan":
        plan = planner.build_plan(fleet, args.goal)
        _print_plan(plan)
        return EXIT_OK

    if args.command == "run":
        plan = planner.build_plan(fleet, args.goal)
        results, run_status = engine.execute_plan(
            fleet,
            plan,
            execute=args.execute,
            approve=args.yes,
        )
        if args.json:
            print(
                json.dumps(
                    {
                        "run_id": plan["run_id"],
                        "goal": plan["goal"],
                        "risk": plan["risk"],
                        "run_status": run_status,
                        "results": [result.as_dict() for result in results],
                    },
                    indent=2,
                )
            )
        else:
            _print_plan(plan)
            _print_results(results, run_status)
        if run_status == "executed" or run_status == "dry_run":
            return EXIT_OK
        if run_status == "needs_yes":
            return EXIT_NEEDS_YES
        return EXIT_BLOCKED

    if args.command == "audit":
        ok, message = verify()
        if not ok:
            print(f"audit verification failed: {message}", file=sys.stderr)
            return EXIT_BLOCKED
        for entry in recent(limit=args.limit):
            event = entry.get("event", {})
            print(
                f"{entry.get('ts', '')} {event.get('mode', ''):9} "
                f"{event.get('status', ''):12} {event.get('goal', '')}"
            )
        return EXIT_OK

    if args.command == "serve":
        serve()
        return EXIT_OK

    if args.command == "mcp":
        return mcp_main()

    return EXIT_ERROR


# Module-like namespaces so the consolidated CLI/API can use the same names.
import types as _types

planner = _types.SimpleNamespace(build_plan=build_plan)
audit = _types.SimpleNamespace(
    append=append,
    recent=recent,
    verify=verify,
    DEFAULT_AUDIT=DEFAULT_AUDIT,
)
executors = _types.SimpleNamespace(EXECUTORS=EXECUTORS, registry_search=registry_search, activity_log=activity_log, audit_verify=audit_verify, plan_preview=plan_preview)
engine = _types.SimpleNamespace(execute_plan=execute_plan)
registry = _types.SimpleNamespace(load_fleet=load_fleet, RegistryError=RegistryError)


if __name__ == "__main__":
    raise SystemExit(main())
