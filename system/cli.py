"""Command line interface for the jahid11978 system."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Optional

from . import engine, planner
from .registry import RegistryError, load_fleet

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
            from .executors import backend_status

            try:
                payload = backend_status()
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
        from .audit import recent, verify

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
        from .api import serve

        serve()
        return EXIT_OK

    return EXIT_ERROR


if __name__ == "__main__":
    raise SystemExit(main())