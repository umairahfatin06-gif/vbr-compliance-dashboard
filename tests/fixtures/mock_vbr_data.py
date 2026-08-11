"""
Mock VBR data used for building and testing the compliance module
and fetch module before real TestPod / VBR REST API access is
available.

This file simulates the TWO separate things the real fetch module
will eventually pull from VBR:
    1. vm_inventory   -> the list of VMs that SHOULD be backed up
    2. backup_status  -> the list of backup job results VBR reports

The VmInventoryEntry/BackupStatusEntry shapes are defined in
app/fetch/vbr_client.py, not here - that's the fetch layer's real
contract (what get_vm_inventory() and get_backup_status() promise
to return), so it belongs with the production code, not the test
fixture. This file only supplies data conforming to that contract.
"""

from app.fetch.vbr_client import BackupStatusEntry, VmInventoryEntry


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
