"""
Unit tests for app/store.py - the persistence layer for the latest
compliance check result.

All tests use pytest's built-in `tmp_path` fixture (a fresh, empty
temporary folder for each test) rather than touching the project's
real data/latest_result.json. This means tests can never corrupt
real data, and never interfere with each other.
"""

from datetime import datetime

from app.compliance.checker import ComplianceResult, ComplianceStatus
from app.store import load_latest_result, save_latest_result


def test_load_returns_none_when_no_file_exists(tmp_path):
    missing_path = tmp_path / "does_not_exist.json"

    results, checked_at = load_latest_result(path=missing_path)

    assert results is None
    assert checked_at is None


def test_save_then_load_round_trip(tmp_path):
    path = tmp_path / "latest_result.json"
    original = [
        ComplianceResult(
            "web01", ComplianceStatus.COMPLIANT,
            "Backup succeeded within the compliance window.",
        ),
        ComplianceResult(
            "db01", ComplianceStatus.FAILED,
            "Last run status was 'Failed'.",
        ),
    ]
    checked_at = datetime(2026, 8, 10, 9, 0, 0)

    save_latest_result(original, checked_at, path=path)
    loaded_results, loaded_checked_at = load_latest_result(path=path)

    assert loaded_checked_at == checked_at
    # ComplianceResult is a @dataclass, so == compares field values,
    # not object identity - this confirms the data survived the
    # round trip through JSON unchanged.
    assert loaded_results == original


def test_save_creates_parent_directory_if_missing(tmp_path):
    # A nested path whose parent folders don't exist yet - proves
    # save_latest_result() doesn't crash on a brand new checkout
    # where data/ hasn't been created yet.
    path = tmp_path / "nested" / "folder" / "latest_result.json"

    save_latest_result([], checked_at=datetime(2026, 8, 10), path=path)

    assert path.exists()


def test_save_overwrites_previous_result(tmp_path):
    path = tmp_path / "latest_result.json"

    first_check = [ComplianceResult("web01", ComplianceStatus.COMPLIANT, "ok")]
    second_check = [ComplianceResult("web01", ComplianceStatus.FAILED, "broke later")]

    save_latest_result(first_check, datetime(2026, 8, 1), path=path)
    save_latest_result(second_check, datetime(2026, 8, 10), path=path)

    loaded_results, loaded_checked_at = load_latest_result(path=path)

    # Only the SECOND check should remain - "latest" means latest.
    assert loaded_results == second_check
    assert loaded_checked_at == datetime(2026, 8, 10)
