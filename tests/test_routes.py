"""
Tests for the Flask routes under the PUSH architecture.

    GET /         still displays whatever was last stored, with no
                  side effects (same guarantee as before).
    POST /ingest  is the new entry point - receives data pushed in
                  from the VBR server's PowerShell script.

All tests use monkeypatch to redirect app.store.STORAGE_PATH to a
temporary file, and set a known INGEST_SECRET so tests don't depend
on the real .env value.
"""

from app import create_app


TEST_SECRET = "test-secret-value"

VALID_PAYLOAD = {
    "vm_inventory": [{"vm_name": "web01"}, {"vm_name": "db01"}],
    "backup_status": [
        {
            "vm_name": "web01",
            "job_name": "Daily-Job",
            "last_run_status": "Success",
            "last_run_time": "2026-08-11T02:00:00",
        },
    ],
}


def _client(tmp_path, monkeypatch):
    monkeypatch.setattr("app.store.STORAGE_PATH", tmp_path / "latest_result.json")
    monkeypatch.setattr("app.web.routes.INGEST_SECRET", TEST_SECRET)
    return create_app().test_client()


def test_get_dashboard_before_any_data_shows_no_result(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    response = client.get("/")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "No compliance data has been received yet" in html


def test_get_dashboard_never_calls_check_compliance(tmp_path, monkeypatch):
    """GET / must have zero side effects - proven by making
    check_compliance blow up if called, and confirming GET / still
    succeeds anyway (because it should never reach that code path)."""
    client = _client(tmp_path, monkeypatch)

    def explode(*args, **kwargs):
        raise AssertionError("GET / must never call check_compliance")

    monkeypatch.setattr("app.web.routes.check_compliance", explode)

    response = client.get("/")
    assert response.status_code == 200


def test_ingest_rejects_missing_key(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    response = client.post("/ingest", json=VALID_PAYLOAD)

    assert response.status_code == 401


def test_ingest_rejects_wrong_key(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    response = client.post(
        "/ingest", json=VALID_PAYLOAD,
        headers={"X-Ingest-Key": "wrong-key"},
    )

    assert response.status_code == 401


def test_ingest_rejects_malformed_body(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    response = client.post(
        "/ingest", json={"vm_inventory": "not a list"},
        headers={"X-Ingest-Key": TEST_SECRET},
    )

    assert response.status_code == 400


def test_ingest_accepts_valid_payload_and_stores_result(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    response = client.post(
        "/ingest", json=VALID_PAYLOAD,
        headers={"X-Ingest-Key": TEST_SECRET},
    )

    assert response.status_code == 200
    assert response.get_json()["vm_count"] == 2


def test_dashboard_shows_data_after_ingest(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    client.post(
        "/ingest", json=VALID_PAYLOAD,
        headers={"X-Ingest-Key": TEST_SECRET},
    )
    response = client.get("/")
    html = response.get_data(as_text=True)

    assert "web01" in html
    assert "Missing" in html  # db01 has no matching backup_status entry
    assert "Last checked:" in html


def test_result_persists_across_new_app_instance(tmp_path, monkeypatch):
    """Simulates a real restart: a brand new app instance, with
    /ingest never called on it, should still see data pushed
    earlier - proving persistence comes from disk, not memory."""
    monkeypatch.setattr("app.store.STORAGE_PATH", tmp_path / "latest_result.json")
    monkeypatch.setattr("app.web.routes.INGEST_SECRET", TEST_SECRET)

    first_app_client = create_app().test_client()
    first_app_client.post(
        "/ingest", json=VALID_PAYLOAD,
        headers={"X-Ingest-Key": TEST_SECRET},
    )

    # A completely separate app instance - /ingest is NOT called here.
    second_app_client = create_app().test_client()
    response = second_app_client.get("/")
    html = response.get_data(as_text=True)

    assert "web01" in html
