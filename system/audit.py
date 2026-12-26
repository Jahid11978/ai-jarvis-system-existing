"""Append-only, hash-changed audit log."""

from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_AUDIT = ROOT / "state" / "audit.jsonl"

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