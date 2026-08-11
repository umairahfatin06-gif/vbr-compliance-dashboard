"""
VBR REST API client.

This module is the ONLY place in the project allowed to know about
VBR's real REST API - its URL, authentication, and response format.
Everything else (checker.py, routes.py) only ever calls the two
functions below, and never cares whether the data came from a real
HTTP request or from mock data.

CURRENT STATUS: real TestPod/VBR REST API access is not yet
available. Both functions below currently return mock data instead
of making a real HTTP request. Every real-API detail that would be
needed (URL, authentication, endpoint paths, real response fields)
is marked with an explicit TODO - none of it is guessed or invented,
since building against a wrong assumption here would mean throwing
away real work later, which is exactly what we're trying to avoid.

WHEN REAL ACCESS ARRIVES: only the INSIDE of get_vm_inventory() and
get_backup_status() needs to change, to make a real HTTP request
instead of returning mock data. Their names, arguments, and return
shape (the TypedDicts below) should NOT change - the rest of the
project is built against that contract, not against VBR's actual
response format.
"""

from __future__ import annotations

from typing import TypedDict


class VmInventoryEntry(TypedDict):
    """One VM that is expected to be backed up."""
    vm_name: str


class BackupStatusEntry(TypedDict):
    """One backup job's most recent result for a given VM."""
    vm_name: str
    job_name: str
    last_run_status: str   # "Success" | "Failed" | "Warning"
    last_run_time: str     # ISO 8601 string, e.g. "2026-08-09T02:00:00"


def get_vm_inventory() -> list[VmInventoryEntry]:
    """
    Return the list of VMs that are expected to be backed up.

    TODO (blocked on TestPod/VBR REST API access - do not guess):
        - Confirm the real VBR REST API base URL for this environment.
        - Confirm the authentication method (API key? token exchange?
          username/password?).
        - Confirm the actual endpoint that returns VM inventory.
        - Confirm the real field names/casing in VBR's JSON response,
          and translate them into VmInventoryEntry's shape here - the
          rest of the app should never see VBR's raw response format
          directly, only this already-translated shape.

    Until those are confirmed, this returns mock data conforming to
    the same contract, imported lazily (inside the function, not at
    the top of this file) to avoid a circular import with
    tests/fixtures/mock_vbr_data.py, which imports the types defined
    above.
    """
    from tests.fixtures.mock_vbr_data import vm_inventory
    return vm_inventory


def get_backup_status() -> list[BackupStatusEntry]:
    """
    Return the most recent backup job status for each VM VBR knows
    about.

    TODO (blocked on TestPod/VBR REST API access - do not guess):
        - Confirm the real endpoint that returns backup job status.
        - Confirm how VBR represents "last run status" in real
          responses (may not exactly be the strings "Success" /
          "Failed" / "Warning" used in our mock data - translate
          here if VBR's real values differ).
        - Confirm the real timestamp format VBR returns, and
          parse/convert it into ISO 8601 here if it differs.

    Until those are confirmed, this returns mock data conforming to
    the same contract (see get_vm_inventory() above for why the
    import is inside the function).
    """
    from tests.fixtures.mock_vbr_data import backup_status
    return backup_status
