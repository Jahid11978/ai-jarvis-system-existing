#!/usr/bin/env python3
"""Materialize skill/tool specs from registry/fleet.json.

The registry is the source of truth for ids, names, categories, owners, and status.
This script writes skills/<id>.json, tools/<id>.json, and skills-tools/index.json.
`--check` verifies the committed build. It never activates a tool or changes a
status; unwired tools remain explicitly not wired.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
FLEET = ROOT / "registry" / "fleet.json"
SKILLS_DIR = ROOT / "skills"
TOOLS_DIR = ROOT / "tools"
INDEX = ROOT / "skills-tools" / "index.json"

TEXT_FIELDS = ("purpose", "validation", "examples")
LIST_FIELDS = ("inputs", "outputs", "permissions")
BOOL_FIELDS = ("read_only", "wired")
STRING_FIELDS = ("execution",)

READ_ONLY_PERMISSIONS = frozenset(
    {"read_registry", "read_audit", "search_registry", "read_backend"}
)
APPROVAL_ONLY = frozenset({"approval_required"})

# The eight tool executors that are actually wired and read-only in the core.
WIRED_TOOLS = {
    "TL-04": "activity_log",
    "TL-05": "registry_search",
    "TL-06": "registry_search",
    "TL-11": "file_reader",
    "TL-12": "db_query",
    "TL-24": "backend.status",
    "TL-25": "mcp_status",
    "TL-26": "plan_preview",
    "TL-03": "agent_inspect",
    "TL-01": "command_preview",
    "TL-07": "github_read",
    "TL-08": "analytics_read",
    "TL-22": "report_preview",
    "TL-27": "sdk_surface",
}


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be a non-empty string")
    return value.strip()


def _string_list(value: Any, label: str) -> list[str]:
    if not isinstance(value, list) or not value:
        raise ValueError(f"{label} must be a non-empty array")
    if not all(isinstance(item, str) and item.strip() for item in value):
        raise ValueError(f"{label} must contain non-empty strings")
    return list(value)


def _bool(value: Any, label: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{label} must be a boolean")
    return value


def _permissions(value: Any) -> list[str]:
    permissions = _string_list(value, "permissions")
    allowed = READ_ONLY_PERMISSIONS | APPROVAL_ONLY
    bad = sorted(set(permissions) - allowed)
    if bad:
        raise ValueError(f"permissions contains non-read-only/approval entries: {bad}")
    return permissions


def _skill_spec(
    purpose: str,
    inputs: list[str],
    outputs: list[str],
    validation: str,
    examples: list[str],
) -> dict[str, Any]:
    return {
        "purpose": _text(purpose, "purpose"),
        "inputs": _string_list(inputs, "inputs"),
        "outputs": _string_list(outputs, "outputs"),
        "validation": _text(validation, "validation"),
        "examples": _string_list(examples, "examples"),
        "permissions": [],
        "read_only": True,
        "wired": False,
        "execution": "capability",
    }


def _tool_spec(
    purpose: str,
    inputs: list[str],
    outputs: list[str],
    validation: str,
    examples: list[str],
    *,
    wired: bool,
    read_only: bool,
    execution: str,
    permissions: list[str],
) -> dict[str, Any]:
    if wired and not read_only:
        raise ValueError(f"wired tool must be read-only: {purpose}")
    if wired and execution not in WIRED_TOOLS.values():
        raise ValueError(f"wired tool has unknown executor: {execution}")
    return {
        "purpose": _text(purpose, "purpose"),
        "inputs": _string_list(inputs, "inputs"),
        "outputs": _string_list(outputs, "outputs"),
        "validation": _text(validation, "validation"),
        "examples": _string_list(examples, "examples"),
        "permissions": _permissions(permissions),
        "read_only": _bool(read_only, "read_only"),
        "wired": _bool(wired, "wired"),
        "execution": _text(execution, "execution"),
    }


SKILL_SPECS: dict[str, dict[str, Any]] = {
    "SK-01": _skill_spec(
        "Coordinate agents, tasks, and steps into a read-only plan.",
        ["goal", "registry context"],
        ["plan", "routing", "risks"],
        "Every step maps to an agent/tool or is blocked; no consequential action without YES.",
        ["Given a goal, produce a step plan", "Identify blocked steps"],
    ),
    "SK-02": _skill_spec(
        "Find, read, and summarize sources with citations; no fetching without approval.",
        ["query", "source constraints"],
        ["findings", "citations", "gaps"],
        "Claims cite sources/ids; no fetch/write; gaps explicit.",
        ["Summarize a query with sources", "List unsupported claims"],
    ),
    "SK-03": _skill_spec(
        "Inspect code/repos and propose focused changes/tests; no writes/pushes without approval.",
        ["change request", "repo/test context"],
        ["proposal", "test plan", "risks"],
        "Every proposal cites context; no edit/push; risks explicit.",
        ["Review a change", "List missing tests"],
    ),
    "SK-04": _skill_spec(
        "Watch backend/service health and report drift; no changes.",
        ["endpoint/status", "expected"],
        ["status", "drift", "next checks"],
        "Read-only observations; no restart/write; drift quantified.",
        ["Compare reported counts", "Flag drift"],
    ),
    "SK-05": _skill_spec(
        "Store/retrieve decisions, tests, incidents, and lessons without secrets/personal data.",
        ["approved records", "query"],
        ["entries", "relevance", "redaction checks"],
        "No secrets/personal data; evidence cited; no write.",
        ["Summarize an incident", "Propose a lesson"],
    ),
    "SK-06": _skill_spec(
        "Review auth, secrets, input validation, permissions, and dependencies; redact secrets.",
        ["registry/audit", "manifest"],
        ["findings", "severity", "safe checks"],
        "No secret values; evidence ids; no remediation.",
        ["Review dependencies", "Scan redacted patterns"],
    ),
    "SK-07": _skill_spec(
        "Decompose goals into ordered steps, priorities, estimates, and review points.",
        ["goal", "constraints"],
        ["plan", "steps", "risks"],
        "Every step has owner/tool or is blocked; YES requirement explicit.",
        ["Plan a task", "Identify dependencies"],
    ),
    "SK-08": _skill_spec(
        "Read/classify/draft email replies; no send without approval.",
        ["approved message/thread", "context"],
        ["classification", "draft", "missing info"],
        "No send; draft cites context; approval flagged.",
        ["Triage an inbox message", "Draft a reply"],
    ),
    "SK-09": _skill_spec(
        "Read/propose calendar availability and events; no booking without approval.",
        ["approved schedule", "constraints"],
        ["options", "conflicts", "proposal"],
        "No booking/write; conflicts explicit; approval flagged.",
        ["Propose a meeting time", "Check conflicts"],
    ),
    "SK-10": _skill_spec(
        "Create/review outlines, summaries, and doc checklists; no publish without approval.",
        ["approved source", "doc type", "checklist"],
        ["outline", "review", "gaps"],
        "No claim without source; no publish; checklist complete.",
        ["Outline a doc", "Review a draft"],
    ),
    "SK-11": _skill_spec(
        "Create/track/follow up tasks from approved context; no external writes without approval.",
        ["approved items", "owners", "due"],
        ["task list", "updates", "follow-ups"],
        "No external write; ownership/due explicit; approval flagged.",
        ["Build a task list", "Draft a follow-up"],
    ),
    "SK-12": _skill_spec(
        "Summarize approved notes and extract decisions/actions/owners; no scheduling.",
        ["approved notes", "participants"],
        ["summary", "actions", "decisions"],
        "Every action has evidence; no scheduling; ambiguity flagged.",
        ["Summarize notes", "List actions"],
    ),
    "SK-13": _skill_spec(
        "Look up/manage contact metadata from approved sources; no sharing without approval.",
        ["approved contact data", "query"],
        ["matches", "details", "redaction"],
        "No secrets/personal data leakage; no sharing; approval flagged.",
        ["Find a contact", "Review metadata"],
    ),
    "SK-14": _skill_spec(
        "Capture/organize/search notes from approved inputs; no secrets.",
        ["approved notes", "query"],
        ["notes", "tags", "search results"],
        "No secrets/personal data; evidence; no write.",
        ["Search notes", "Group notes"],
    ),
    "SK-15": _skill_spec(
        "Classify/prioritize inbox items and draft replies; no send.",
        ["approved inbox", "policy"],
        ["labels", "priority", "drafts"],
        "No send; priority justified; missing info explicit.",
        ["Triage a message", "Draft a response"],
    ),
    "SK-16": _skill_spec(
        "Review inventory/policy and propose organization; no moves/writes.",
        ["file inventory", "policy"],
        ["proposals", "risks", "dry-run checks"],
        "No move/delete/write; every proposal has a dry-run check.",
        ["Propose grouping", "Find duplicates"],
    ),
    "SK-17": _skill_spec(
        "Draft reports from approved inputs; no publish.",
        ["approved data", "audience", "format"],
        ["outline", "draft", "gaps"],
        "No claim without source; no publish; gaps explicit.",
        ["Draft a status report", "Review a report"],
    ),
    "SK-18": _skill_spec(
        "Generate/iterate design variants from approved direction; no publish.",
        ["brief", "constraints", "variants"],
        ["variants", "rationale", "next checks"],
        "No claim without brief; no publish; variant rationale.",
        ["Generate variants", "Review a batch"],
    ),
    "SK-19": _skill_spec(
        "Transcribe/validate/enter data from approved sources; no external writes without approval.",
        ["source data", "schema", "rules"],
        ["records", "errors", "validation"],
        "No external write; schema/errors explicit; approval flagged.",
        ["Validate a CSV", "Correct a record"],
    ),
    "SK-20": _skill_spec(
        "Draft follow-ups/reminder sequences from approved context; no send/schedule.",
        ["approved tasks", "context", "timing"],
        ["follow-ups", "timing", "approval"],
        "No send/schedule; timing grounded; approval flagged.",
        ["Draft a follow-up", "Find overdue items"],
    ),
    "SK-21": _skill_spec(
        "Inventory storage and flag duplicates/orphans; no changes.",
        ["storage inventory", "policy"],
        ["inventory", "duplicates", "orphans"],
        "Read-only; no changes; counts/ids explicit.",
        ["Find duplicates", "Map storage"],
    ),
    "SK-22": _skill_spec(
        "Build/read-only voice prompts and transcript summaries; no audio send.",
        ["approved voice data", "transcripts"],
        ["prompts", "summaries", "gaps"],
        "No audio/send; approved data; no execution.",
        ["Draft a voice prompt", "Summarize a transcript"],
    ),
    "SK-23": _skill_spec(
        "Classify/draft chat replies from approved context; no send.",
        ["approved messages", "policy"],
        ["intent", "reply draft", "missing info"],
        "No send; context cited; intent explicit.",
        ["Triage chat", "Draft a reply"],
    ),
    "SK-24": _skill_spec(
        "Draft reminders from approved tasks; no scheduling.",
        ["approved tasks", "timing"],
        ["reminder drafts", "timing", "approval"],
        "No schedule; timing grounded; approval flagged.",
        ["Draft a reminder", "Find due items"],
    ),
    "SK-25": _skill_spec(
        "Draft alerts/notifications from approved events; no sending.",
        ["approved events", "channels", "policy"],
        ["alerts", "channels", "approval"],
        "No send; event/channel explicit; approval flagged.",
        ["Draft an alert", "Choose a channel"],
    ),
    "SK-26": _skill_spec(
        "Read repo/issues/PRs and propose actions; no push/merge without approval.",
        ["approved repo context", "query"],
        ["findings", "proposals", "risks"],
        "No write/push/merge; evidence ids; approval flagged.",
        ["Review an issue", "Propose a PR action"],
    ),
    "SK-27": _skill_spec(
        "Read/fill forms from approved data; no submission without approval.",
        ["approved form/data", "rules"],
        ["fields", "validation", "submission draft"],
        "No submit; validation errors explicit; approval flagged.",
        ["Fill a form draft", "Check required fields"],
    ),
}

TOOL_SPECS: dict[str, dict[str, Any]] = {
    "TL-01": _tool_spec(
        "Preview a local command/plan without executing it.",
        ["command", "registry"],
        ["risk", "requires_yes", "blocked", "preview"],
        "Read-only preview; no execution; consequential/unknown commands require YES or fail closed.",
        ["Preview a read-only command", "Request a consequential command"],
        wired=True, read_only=True, execution="command_preview",
        permissions=["read_registry", "read_audit", "read_backend"],
    ),
    "TL-02": _tool_spec(
        "Capture/convert voice input to text.",
        ["audio", "language"],
        ["transcript", "confidence"],
        "No audio send; privacy/retention policy; external hardware.",
        ["Transcribe a short clip", "Report confidence"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-03": _tool_spec(
        "List/select/inspect agents without activating them.",
        ["agent id", "registry"],
        ["agent list", "details"],
        "Read-only registry; no activation without YES.",
        ["List live agents", "Inspect one agent"],
        wired=True, read_only=True, execution="agent_inspect",
        permissions=["read_registry", "search_registry", "read_audit"],
    ),
    "TL-04": _tool_spec(
        "Read the hash-changed activity log.",
        ["limit", "cursor"],
        ["entries", "prev/hash", "ok"],
        "Read-only; verify hash chain; no writes.",
        ["Read recent entries", "Verify the chain"],
        wired=True, read_only=True, execution="activity_log",
        permissions=["read_registry", "read_audit", "search_registry"],
    ),
    "TL-05": _tool_spec(
        "Search skills by text/collection.",
        ["query", "collection", "limit"],
        ["matches", "total"],
        "Read-only registry search; invalid collection fails closed.",
        ["Find a skill", "Limit results"],
        wired=True, read_only=True, execution="registry_search",
        permissions=["read_registry", "search_registry", "read_audit"],
    ),
    "TL-06": _tool_spec(
        "Search tools by text/collection.",
        ["query", "collection", "limit"],
        ["matches", "total"],
        "Read-only registry search; invalid collection fails closed.",
        ["Find a tool", "Limit results"],
        wired=True, read_only=True, execution="registry_search",
        permissions=["read_registry", "search_registry", "read_audit"],
    ),
    "TL-07": _tool_spec(
        "Read public GitHub repository data.",
        ["repo", "section", "query"],
        ["data", "rate limit", "errors"],
        "Read-only/public; no write/push; token scope/approval for private; no secrets in output.",
        ["Read a repo", "List open issues", "Read a README"],
        wired=True, read_only=True, execution="github_read",
        permissions=["read_registry", "read_backend"],
    ),
    "TL-08": _tool_spec(
        "Aggregate local metrics and render chart data.",
        ["source", "chart", "limit"],
        ["series", "summary", "chart data"],
        "Read-only local CSV/JSON aggregation; no secrets; source explicit.",
        ["Chart CPU", "Compare time ranges"],
        wired=True, read_only=True, execution="analytics_read",
        permissions=["read_registry", "read_audit"],
    ),
    "TL-09": _tool_spec(
        "Read/write memory entries with redaction.",
        ["namespace", "entry", "query"],
        ["entries", "write status"],
        "No secrets/personal data; write requires approval; redaction.",
        ["Read a namespace", "Write a redacted entry"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-10": _tool_spec(
        "Search the web and return citations.",
        ["query", "filters"],
        ["results", "urls", "snippets"],
        "No fetch/write; citations; provider credentials/approval.",
        ["Search a query", "Return citations"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-11": _tool_spec(
        "Read approved files.",
        ["path", "allowlist"],
        ["text", "metadata", "errors"],
        "Read-only/allowlist; no secrets; no write.",
        ["Read an allowlisted file", "Reject a secret path"],
        wired=True, read_only=True, execution="file_reader", permissions=["read_registry", "read_audit"],
    ),
    "TL-12": _tool_spec(
        "Run read-only SQL queries.",
        ["query", "connection scope"],
        ["rows", "schema", "errors"],
        "Read-only/allowlist; no writes; local SQLite.",
        ["Run a SELECT", "Reject a write"],
        wired=True, read_only=True, execution="db_query", permissions=["read_registry", "read_audit"],
    ),
    "TL-13": _tool_spec(
        "Send/receive email.",
        ["account", "message", "thread"],
        ["sent/received", "status"],
        "No send without approval; secrets/privacy; external.",
        ["Draft a reply", "Send after approval"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-14": _tool_spec(
        "Book/propose calendar events.",
        ["calendar", "time", "attendees"],
        ["booking/proposal", "status"],
        "No booking without approval; conflicts; external.",
        ["Propose a time", "Book after approval"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-15": _tool_spec(
        "Send/receive chat messages.",
        ["channel", "message", "thread"],
        ["sent/received", "status"],
        "No send without approval; privacy; external.",
        ["Draft a message", "Send after approval"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-16": _tool_spec(
        "Send notifications/alerts.",
        ["channel", "event", "message"],
        ["sent", "status"],
        "No send without approval; dedupe/privacy; external.",
        ["Draft an alert", "Send after approval"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-17": _tool_spec(
        "Create/schedule reminders.",
        ["task", "due", "channel"],
        ["reminder", "status"],
        "No schedule without approval; timezone/privacy; external.",
        ["Draft a reminder", "Schedule after approval"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-18": _tool_spec(
        "Transcribe/summarize meetings.",
        ["audio/transcript", "participants"],
        ["summary", "actions", "gaps"],
        "No secret/personal data; evidence; external/approval.",
        ["Summarize a meeting", "Extract actions"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-19": _tool_spec(
        "Schedule/plan jobs.",
        ["job", "cron", "constraints"],
        ["schedule", "conflicts"],
        "No schedule without approval; idempotency; external.",
        ["Preview a schedule", "Schedule after approval"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-20": _tool_spec(
        "Trigger/inspect GitHub Actions.",
        ["repo", "workflow", "ref"],
        ["run status/logs"],
        "No write/secret exposure; approval; external.",
        ["Inspect a run", "Trigger after approval"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-21": _tool_spec(
        "Fill/submit forms.",
        ["form", "data", "rules"],
        ["filled form", "validation", "submit status"],
        "No submit without approval; validation; external.",
        ["Fill a draft", "Submit after approval"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-22": _tool_spec(
        "Build a local report draft from approved data.",
        ["data", "template", "audience"],
        ["report", "gaps"],
        "No claim without source; no publish; local preview only.",
        ["Draft a report", "Review gaps"],
        wired=True, read_only=True, execution="report_preview",
        permissions=["read_registry", "read_audit"],
    ),
    "TL-23": _tool_spec(
        "Generate design variants.",
        ["brief", "style", "constraints"],
        ["variants", "rationale"],
        "No publish; brief/constraints; external/approval.",
        ["Generate variants", "Review a batch"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
    "TL-24": _tool_spec(
        "Check backend status.",
        ["endpoint", "timeout"],
        ["status", "counts", "drift"],
        "Read-only status; no restart/write; drift explicit.",
        ["Check status", "Compare counts"],
        wired=True, read_only=True, execution="backend.status",
        permissions=["read_backend", "read_audit"],
    ),
    "TL-25": _tool_spec(
        "Expose read-only MCP tools.",
        ["JSON-RPC request", "registry"],
        ["response", "error"],
        "Read-only tools; malformed requests fail closed; no writes.",
        ["Call a read-only tool", "Send a malformed request"],
        wired=True, read_only=True, execution="mcp_status",
        permissions=["read_registry", "search_registry", "read_audit"],
    ),
    "TL-26": _tool_spec(
        "Preview plans through the CLI executor.",
        ["goal", "options"],
        ["plan", "steps", "risks"],
        "Read-only plan preview; no execution; missing executor blocked.",
        ["Preview a goal", "Identify blocked steps"],
        wired=True, read_only=True, execution="plan_preview",
        permissions=["read_registry", "search_registry", "read_audit"],
    ),
    "TL-27": _tool_spec(
        "Expose the local SDK/integration surface.",
        ["api", "client"],
        ["surface", "docs"],
        "Read-only/approved; no secrets; external client creation blocked.",
        ["List methods", "Inspect the surface"],
        wired=True, read_only=True, execution="sdk_surface",
        permissions=["read_registry", "search_registry", "read_backend"],
    ),
    "TL-28": _tool_spec(
        "Inspect/trigger CI/CD.",
        ["repo", "pipeline", "ref"],
        ["status", "logs", "actions"],
        "No deploy/write without approval; approval/external; read-only inspection.",
        ["Inspect a pipeline", "Trigger after approval"],
        wired=False, read_only=False, execution="not wired", permissions=["approval_required"],
    ),
}


def build_spec(item: dict[str, Any], kind: str, spec: dict[str, Any]) -> dict[str, Any]:
    if kind == "skill":
        if spec["wired"] or not spec["read_only"]:
            raise ValueError(f"skill {item.get('id')} must be read-only and unwired")
        if spec["execution"] != "capability":
            raise ValueError(f"skill {item.get('id')} has invalid execution")
    else:
        expected_wired = item.get("id") in WIRED_TOOLS
        if spec["wired"] != expected_wired:
            raise ValueError(f"tool {item.get('id')}: wired mismatch")
        if expected_wired and spec["execution"] != WIRED_TOOLS[item["id"]]:
            raise ValueError(f"tool {item.get('id')}: executor mismatch")
        if expected_wired and not spec["read_only"]:
            raise ValueError(f"tool {item.get('id')}: wired tool must be read-only")

    identity = {
        "id": item.get("id"),
        "name": item.get("name"),
        "category": item.get("category"),
        "owner": item.get("owner"),
        "status": item.get("status"),
    }
    return {**identity, **spec}


def build(fleet: dict[str, Any]) -> dict[str, str]:
    files: dict[str, str] = {}
    skills = fleet.get("skills", [])
    tools = fleet.get("tools", [])
    if not isinstance(skills, list) or not isinstance(tools, list):
        raise ValueError("fleet.skills/tools must be arrays")

    for item in skills:
        spec = SKILL_SPECS.get(item["id"])
        if spec is None:
            raise ValueError(f"missing skill spec: {item['id']}")
        rel = f"skills/{item['id']}.json"
        files[rel] = json.dumps(build_spec(item, "skill", spec), indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    for item in tools:
        spec = TOOL_SPECS.get(item["id"])
        if spec is None:
            raise ValueError(f"missing tool spec: {item['id']}")
        rel = f"tools/{item['id']}.json"
        files[rel] = json.dumps(build_spec(item, "tool", spec), indent=2, sort_keys=True, ensure_ascii=False) + "\n"

    wired = [item["id"] for item in tools if item["id"] in WIRED_TOOLS]
    index = {
        "source": "registry/fleet.json",
        "counts": {
            "skills": len(skills),
            "tools": len(tools),
            "specs": len(skills) + len(tools),
            "wired_tools": len(wired),
            "unwired_tools": len(tools) - len(wired),
        },
        "wired_tools": wired,
        "skills": [f"skills/{item['id']}.json" for item in skills],
        "tools": [f"tools/{item['id']}.json" for item in tools],
    }
    files["skills-tools/index.json"] = json.dumps(index, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    return files


def check(fleet: dict[str, Any]) -> list[str]:
    try:
        expected = build(fleet)
    except ValueError as exc:
        return [str(exc)]

    errors: list[str] = []
    for rel, content in expected.items():
        path = ROOT / rel
        if not path.exists():
            errors.append(f"missing generated spec file: {rel}")
        elif path.read_text(encoding="utf-8") != content:
            errors.append(f"stale generated spec file: {rel} (run scripts/build_skills_tools.py)")

    folders = {"skills": "skills", "tools": "tools"}
    for collection in ("skills", "tools"):
        for item in fleet.get(collection, []):
            label = folders[collection]
            if item.get("fields_undefined") not in (None, []):
                errors.append(f"{label} {item.get('id')}: fields_undefined is not empty")
            expected_rel = f"{label}/{item['id']}.json"
            if item.get("spec") != expected_rel:
                errors.append(f"{label} {item.get('id')}: spec path is not {expected_rel}")
    return errors


def write(files: dict[str, str]) -> None:
    for rel, content in files.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def load_fleet(path: Path = FLEET) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"fleet not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"fleet is not valid JSON: {path}: {exc}") from exc


def main(argv: list[str]) -> int:
    try:
        fleet = load_fleet()
    except ValueError as exc:
        print(f"SKILLS/TOOLS BUILD: FAIL\n  - {exc}")
        return 1

    if "--check" in argv[1:]:
        errors = check(fleet)
        if errors:
            print("SKILLS/TOOLS BUILD: FAIL")
            for error in errors:
                print(f"  - {error}")
            return 1
        print(f"SKILLS/TOOLS BUILD: PASS ({len(fleet['skills']) + len(fleet['tools'])} specs, 8 wired tools)")
        return 0

    files = build(fleet)
    write(files)
    print(f"SKILLS/TOOLS BUILD: wrote {len(files)} generated files from registry/fleet.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))