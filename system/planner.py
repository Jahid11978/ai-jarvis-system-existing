"""Deterministic goal planning. No external calls and no side effects."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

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