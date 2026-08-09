# VBR Backup Inventory Compliance Dashboard

Automated compliance check for VM backups managed through Veeam Backup &
Replication (VBR). Replaces a manual, monthly, per-VBR-server inventory
check with a scheduled fetch + compliance check + localhost dashboard.

Internship mini-project - Backup & Discovery Engineer, Nimbus Cloud Sdn. Bhd.

## Status

Currently in Month 1 discovery. Built and tested so far, against mock
data (real VBR/TestPod access pending):

- [x] Compliance module (`app/compliance/checker.py`) - fully unit tested
- [x] Flask web layer (`app/web/`) - renders compliance results as a table
- [ ] Real VBR REST API fetch module (`app/fetch/`) - blocked on TestPod access
- [ ] Scheduling (Windows Task Scheduler)

## Project structure

```
app/
    compliance/   - business logic: classifies each VM as
                    Compliant / Missing / Failed / Stale
    fetch/        - will talk to the real VBR REST API (not built yet)
    web/          - Flask routes, templates, static files
config/           - settings (thresholds, VBR endpoint - no secrets)
tests/            - pytest unit tests + mock VBR data fixtures
run.py            - entry point
```

## Running locally

```bash
pip install -r requirements.txt
python run.py
```

Then open http://127.0.0.1:5000

## Running tests

```bash
pytest tests/ -v
```

## Notes

The web layer currently reads from `tests/fixtures/mock_vbr_data.py`
instead of a real fetch module - clearly marked with `PLACEHOLDER`
comments in `app/web/routes.py`. Once VBR REST API access is confirmed,
only the fetch module and those two placeholder lines need to change.
