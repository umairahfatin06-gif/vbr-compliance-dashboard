"""
Compliance checking logic.

This module answers ONE question, for each VM in the inventory:
    "Is this VM's backup situation compliant, and if not, why?"

It knows nothing about VBR, REST APIs, Flask, or HTML. It only
consumes two plain lists (vm_inventory, backup_status) and returns
a list of results. That isolation is deliberate - it's what makes
this module trivially unit-testable without any network access,
and what lets the fetch layer change later without this file
needing to change at all.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum


class ComplianceStatus(Enum):
    """
    The four possible outcomes for a VM, matching the brief's own
    wording: "missing backups, failed backups, stale backups,
    compliant VMs."

    Using an Enum instead of raw strings ("Compliant", "Missing", ...)
    means a typo like "Compliat" becomes a crash at the point of the
    mistake, instead of a silently-wrong comparison somewhere else
    in the codebase later.
    """
    COMPLIANT = "Compliant"
    MISSING = "Missing"
    FAILED = "Failed"
    STALE = "Stale"


@dataclass
class ComplianceResult:
    """One VM's compliance outcome, with a human-readable reason."""
    vm_name: str
    status: ComplianceStatus
    reason: str


# How many hours old a successful backup can be before it's "stale".
# This is a placeholder default - the real value should come from
# your supervisor's answer on what "compliant" means in practice.
DEFAULT_STALE_THRESHOLD_HOURS = 24


def check_compliance(
    vm_inventory: list[dict],
    backup_status: list[dict],
    now: datetime | None = None,
    stale_threshold_hours: int = DEFAULT_STALE_THRESHOLD_HOURS,
) -> list[ComplianceResult]:
    """
    Compare VM inventory against backup status and classify each VM.

    Args:
        vm_inventory: list of {"vm_name": str} - VMs expected to be
            backed up.
        backup_status: list of {"vm_name", "job_name",
            "last_run_status", "last_run_time"} - VBR's reported
            backup job results.
        now: the reference "current time" used to judge staleness.
            Defaults to the real current time, but accepting it as
            a parameter lets tests pass a FIXED time instead - so
            a test doesn't randomly start failing a year from now
            just because real time moved on.
        stale_threshold_hours: how old a successful backup can be
            before it's considered stale.

    Returns:
        One ComplianceResult per VM in vm_inventory, in the same
        order as the input list.
    """
    if now is None:
        now = datetime.now()

    # Index backup_status by vm_name so each lookup is O(1) instead
    # of re-scanning the whole list for every VM in the inventory.
    status_by_vm = {entry["vm_name"]: entry for entry in backup_status}

    results: list[ComplianceResult] = []

    for vm in vm_inventory:
        vm_name = vm["vm_name"]
        entry = status_by_vm.get(vm_name)

        # Rule 1: no entry at all -> no backup job exists.
        if entry is None:
            results.append(ComplianceResult(
                vm_name=vm_name,
                status=ComplianceStatus.MISSING,
                reason="No backup job found for this VM.",
            ))
            continue

        # Rule 2: a job exists, but its last run did not succeed.
        if entry["last_run_status"] != "Success":
            results.append(ComplianceResult(
                vm_name=vm_name,
                status=ComplianceStatus.FAILED,
                reason=f"Last run status was '{entry['last_run_status']}'.",
            ))
            continue

        # Rule 3: last run succeeded - but was it recent enough?
        last_run_time = datetime.fromisoformat(entry["last_run_time"])
        age = now - last_run_time

        if age > timedelta(hours=stale_threshold_hours):
            results.append(ComplianceResult(
                vm_name=vm_name,
                status=ComplianceStatus.STALE,
                reason=(
                    f"Last successful backup was {age.days} day(s) ago "
                    f"(threshold: {stale_threshold_hours}h)."
                ),
            ))
            continue

        # Rule 4: everything checks out.
        results.append(ComplianceResult(
            vm_name=vm_name,
            status=ComplianceStatus.COMPLIANT,
            reason="Backup succeeded within the compliance window.",
        ))

    return results
