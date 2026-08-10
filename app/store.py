"""
Persistent storage for the latest compliance check result.

Why a JSON file instead of just keeping it in a Python variable?
If the app restarts (VM reboot, code update, crash) between the
engineer's monthly checks, an in-memory variable would be lost -
the engineer would open the dashboard to nothing, even though a
real check was run weeks earlier. A small JSON file on disk
survives restarts, which matters specifically because this is
checked only once a month, not continuously.

This module deliberately knows nothing about VBR, Flask, or the
compliance rules - it only knows how to save/load a list of
ComplianceResults plus a timestamp, in a plain JSON-friendly shape.
That isolation means it can be tested on its own, same as checker.py.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from app.compliance.checker import ComplianceResult, ComplianceStatus

# Stored outside app/ (source code) in a top-level data/ folder,
# since this is runtime DATA, not code - mirrors the tests/fixtures
# vs app/ separation used elsewhere in this project.
STORAGE_PATH = Path(__file__).resolve().parent.parent / "data" / "latest_result.json"


def save_latest_result(
    results: list[ComplianceResult],
    checked_at: datetime,
    path: Path | None = None,
) -> None:
    """
    Persist the most recent compliance check to disk.

    `path` defaults to None and is resolved to STORAGE_PATH inside
    the function body (rather than as `path: Path = STORAGE_PATH`
    in the signature). This matters: a default value written
    directly in the signature is locked in once, when Python first
    reads this file - it would NOT respond to a test overriding
    STORAGE_PATH afterwards. Resolving it inside the function body
    looks it up fresh on every call, so tests can redirect storage
    to a temporary location.
    """
    if path is None:
        path = STORAGE_PATH

    path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "checked_at": checked_at.isoformat(),
        "results": [
            {"vm_name": r.vm_name, "status": r.status.value, "reason": r.reason}
            for r in results
        ],
    }

    path.write_text(json.dumps(payload, indent=2))


def load_latest_result(
    path: Path | None = None,
) -> tuple[list[ComplianceResult], datetime] | tuple[None, None]:
    """
    Load the most recent compliance check from disk.

    Returns (None, None) if no check has ever been run yet - this
    is a real, expected state (e.g. the very first time the app
    starts), not an error.

    Same reasoning as save_latest_result() above for why `path`
    defaults to None and is resolved inside the function body.
    """
    if path is None:
        path = STORAGE_PATH

    if not path.exists():
        return None, None

    payload = json.loads(path.read_text())

    checked_at = datetime.fromisoformat(payload["checked_at"])
    results = [
        ComplianceResult(
            vm_name=item["vm_name"],
            status=ComplianceStatus(item["status"]),
            reason=item["reason"],
        )
        for item in payload["results"]
    ]

    return results, checked_at
