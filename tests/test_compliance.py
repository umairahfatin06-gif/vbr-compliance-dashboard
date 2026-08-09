"""
Unit tests for app/compliance/checker.py

Each test isolates ONE compliance outcome (missing, failed, stale,
compliant) with the smallest possible input - rather than only
testing against the full mixed mock_vbr_data fixture. This matters
because if a test using the full mixed fixture fails, you only know
"something broke somewhere" - with one-scenario-per-test, a failure
tells you exactly which rule broke.

The full mock_vbr_data fixture is still used in one combined test
at the bottom, as a sanity check that all four rules work together
correctly on a realistic-shaped dataset.
"""

from datetime import datetime

from app.compliance.checker import ComplianceStatus, check_compliance
from tests.fixtures.mock_vbr_data import backup_status, vm_inventory

# A fixed reference time, so "staleness" never depends on when the
# test happens to run. All test data below is written relative to
# this timestamp.
FIXED_NOW = datetime(2026, 8, 9, 10, 0, 0)


def test_vm_missing_from_backup_status_is_missing():
    inventory = [{"vm_name": "ghost01"}]
    statuses: list[dict] = []  # no backup job exists for ghost01

    results = check_compliance(inventory, statuses, now=FIXED_NOW)

    assert len(results) == 1
    assert results[0].vm_name == "ghost01"
    assert results[0].status == ComplianceStatus.MISSING


def test_failed_last_run_is_failed():
    inventory = [{"vm_name": "web01"}]
    statuses = [{
        "vm_name": "web01",
        "job_name": "Daily-Backup-Job",
        "last_run_status": "Failed",
        "last_run_time": "2026-08-09T02:00:00",
    }]

    results = check_compliance(inventory, statuses, now=FIXED_NOW)

    assert results[0].status == ComplianceStatus.FAILED


def test_old_successful_run_is_stale():
    inventory = [{"vm_name": "svc03"}]
    statuses = [{
        "vm_name": "svc03",
        "job_name": "Weekly-Backup-Job",
        "last_run_status": "Success",
        "last_run_time": "2026-07-20T02:00:00",  # weeks before FIXED_NOW
    }]

    results = check_compliance(inventory, statuses, now=FIXED_NOW)

    assert results[0].status == ComplianceStatus.STALE


def test_recent_successful_run_is_compliant():
    inventory = [{"vm_name": "web01"}]
    statuses = [{
        "vm_name": "web01",
        "job_name": "Daily-Backup-Job",
        "last_run_status": "Success",
        "last_run_time": "2026-08-09T02:00:00",  # same day as FIXED_NOW
    }]

    results = check_compliance(inventory, statuses, now=FIXED_NOW)

    assert results[0].status == ComplianceStatus.COMPLIANT


def test_custom_stale_threshold_is_respected():
    """A backup 10 hours old should be stale under a 5h threshold,
    but compliant under a 24h threshold - proves the threshold is
    actually being used, not hardcoded."""
    inventory = [{"vm_name": "web01"}]
    statuses = [{
        "vm_name": "web01",
        "job_name": "Daily-Backup-Job",
        "last_run_status": "Success",
        "last_run_time": "2026-08-09T00:00:00",  # 10h before FIXED_NOW
    }]

    strict_result = check_compliance(
        inventory, statuses, now=FIXED_NOW, stale_threshold_hours=5
    )
    lenient_result = check_compliance(
        inventory, statuses, now=FIXED_NOW, stale_threshold_hours=24
    )

    assert strict_result[0].status == ComplianceStatus.STALE
    assert lenient_result[0].status == ComplianceStatus.COMPLIANT


def test_empty_inventory_returns_empty_results():
    results = check_compliance([], [], now=FIXED_NOW)
    assert results == []


def test_full_mock_dataset_matches_expected_outcomes():
    """Sanity check: the shared mock_vbr_data fixture, run through
    the real checker, should reproduce the scenario it was designed
    around."""
    results = check_compliance(vm_inventory, backup_status, now=FIXED_NOW)
    outcomes = {r.vm_name: r.status for r in results}

    assert outcomes["web01"] == ComplianceStatus.COMPLIANT
    assert outcomes["db01"] == ComplianceStatus.FAILED
    assert outcomes["app02"] == ComplianceStatus.MISSING
    assert outcomes["svc03"] == ComplianceStatus.STALE
