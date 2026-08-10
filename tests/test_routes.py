"""
Tests for the Flask routes - specifically proving the GET/POST split
actually behaves as designed:
    - GET /            never triggers a fetch or compliance check,
                        and never crashes just because no check has
                        been run yet.
    - POST /run-check  is the ONLY thing that fetches, computes, and
                        persists a result.
    - A result saved by one app instance is visible to a completely
                        separate app instance (proving it's read
                        from disk, not kept in memory).

Every test uses monkeypatch to redirect app.store.STORAGE_PATH to a
temporary file, so these tests never touch the project's real
data/latest_result.json.
"""

from app import create_app


def test_get_dashboard_before_any_check_shows_no_result(tmp_path, monkeypatch):
    monkeypatch.setattr("app.store.STORAGE_PATH", tmp_path / "latest_result.json")

    client = create_app().test_client()
    response = client.get("/")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "No compliance check has been run yet" in html


def test_get_dashboard_never_calls_check_compliance(tmp_path, monkeypatch):
    """GET / must have zero side effects - proven here by making
    check_compliance blow up if called, and confirming GET / still
    succeeds anyway (because it should never reach that code path)."""
    monkeypatch.setattr("app.store.STORAGE_PATH", tmp_path / "latest_result.json")

    def explode(*args, **kwargs):
        raise AssertionError("GET / must never call check_compliance")

    monkeypatch.setattr("app.web.routes.check_compliance", explode)

    client = create_app().test_client()
    response = client.get("/")

    assert response.status_code == 200


def test_post_run_check_stores_result_and_redirects(tmp_path, monkeypatch):
    monkeypatch.setattr("app.store.STORAGE_PATH", tmp_path / "latest_result.json")

    client = create_app().test_client()
    response = client.post("/run-check")

    # 302 = redirect. Confirms run_check() redirects back to the
    # dashboard instead of rendering directly (avoids the browser
    # "resubmit form?" problem described in routes.py).
    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_dashboard_shows_result_after_run_check(tmp_path, monkeypatch):
    monkeypatch.setattr("app.store.STORAGE_PATH", tmp_path / "latest_result.json")

    client = create_app().test_client()
    client.post("/run-check")
    response = client.get("/")
    html = response.get_data(as_text=True)

    assert "web01" in html
    assert "Last checked:" in html


def test_result_persists_across_new_app_instance(tmp_path, monkeypatch):
    """Simulates a real restart (VM reboot, code update): a brand
    new create_app() call, with run-check never called on it, should
    still see the result saved earlier - proving persistence comes
    from the file on disk, not from an in-memory variable."""
    monkeypatch.setattr("app.store.STORAGE_PATH", tmp_path / "latest_result.json")

    first_app_client = create_app().test_client()
    first_app_client.post("/run-check")

    # A completely separate app instance - run-check is NOT called here.
    second_app_client = create_app().test_client()
    response = second_app_client.get("/")
    html = response.get_data(as_text=True)

    assert "web01" in html
