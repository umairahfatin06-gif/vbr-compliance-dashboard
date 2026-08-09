"""
Mock VBR data used for building and testing the compliance module
before real TestPod / VBR REST API access is available.

This file simulates the TWO separate things the real fetch module
will eventually pull from VBR:
    1. vm_inventory   -> the list of VMs that SHOULD be backed up
    2. backup_status  -> the list of backup job results VBR reports

The compliance module (app/compliance/checker.py) is built to consume
exactly this shape. When real VBR access is confirmed, only the fetch
module changes to translate VBR's real response into this same shape
- this file, and the compliance logic, should not need to change.
"""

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


# --- Scenario: a small, deliberately mixed set of VMs -----------------
# web01 -> compliant   (recent successful run)
# db01  -> failed      (most recent run failed)
# app02 -> missing     (in inventory, but no backup job exists at all)
# svc03 -> stale       (last successful run is too old)

vm_inventory: list[VmInventoryEntry] = [
    {"vm_name": "web01"},
    {"vm_name": "db01"},
    {"vm_name": "app02"},
    {"vm_name": "svc03"},
]

backup_status: list[BackupStatusEntry] = [
    {
        "vm_name": "web01",
        "job_name": "Daily-Backup-Job",
        "last_run_status": "Success",
        "last_run_time": "2026-08-09T02:00:00",
    },
    {
        "vm_name": "db01",
        "job_name": "Daily-Backup-Job",
        "last_run_status": "Failed",
        "last_run_time": "2026-08-09T02:00:00",
    },
    {
        "vm_name": "svc03",
        "job_name": "Weekly-Backup-Job",
        "last_run_status": "Success",
        "last_run_time": "2026-07-20T02:00:00",
    },
    # app02 intentionally absent - represents "no backup job exists"
]
