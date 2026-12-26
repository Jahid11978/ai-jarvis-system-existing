"""Execute plans with a fail-closed policy and a hash-changed audit log."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from . import audit, executors

READ_ONLY_EXECUTORS = frozenset(
    {
        "registry.counts",
        "backend.status",
        "registry_search",
        "activity_log",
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