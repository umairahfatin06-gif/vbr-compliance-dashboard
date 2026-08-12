"""
Flask routes for the compliance dashboard.

ARCHITECTURE (updated per supervisor's direction): this is now a
PUSH model, not pull. The WebPage VM never reaches out to VBR.
Instead:

    GET  /        - displays whatever was last stored. Read-only,
                    no side effects, same as before.
    POST /ingest  - receives VM inventory + backup status data
                    PUSHED IN from a PowerShell script running on
                    the VBR server itself (see
                    scripts/powershell/collect_and_send.ps1).
                    Validates it, runs the existing compliance
                    checker, and stores the result.

There is no fetch step here anymore - no PowerShell Remoting, no
subprocess, no Invoke-Command. This file has no idea HOW the data
was collected on the VBR side; it only knows the CONTRACT shape
it expects to receive (VmInventoryEntry / BackupStatusEntry from
app.fetch.vbr_client).
"""

from datetime import datetime

from flask import Blueprint, jsonify, render_template, request

from app.compliance.checker import check_compliance
from app.store import load_latest_result, save_latest_result
from config.settings import INGEST_SECRET, STALE_THRESHOLD_HOURS

web_blueprint = Blueprint(
    "web", __name__,
    template_folder="templates",
    static_folder="static",
)


@web_blueprint.route("/", methods=["GET"])
def dashboard():
    """Display the most recently stored compliance result, if any."""
    results, checked_at = load_latest_result()
    return render_template("dashboard.html", results=results, checked_at=checked_at)


@web_blueprint.route("/ingest", methods=["POST"])
def ingest():
    """
    Receive VM inventory + backup status data pushed in from the
    VBR server's PowerShell script, run the compliance check, and
    store the result.
    """

    # --- Step 1: check the shared secret BEFORE touching the body ---
    # This is the only thing standing between this endpoint and
    # anyone on the network who finds the URL. A wrong or missing
    # key is rejected immediately - we don't even look at the JSON.
    provided_key = request.headers.get("X-Ingest-Key")
    if provided_key != INGEST_SECRET:
        return jsonify({"error": "Invalid or missing X-Ingest-Key header"}), 401

    # --- Step 2: parse and validate the JSON body's shape ---
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Request body must be valid JSON"}), 400

    vm_inventory = payload.get("vm_inventory")
    backup_status = payload.get("backup_status")

    if not isinstance(vm_inventory, list) or not isinstance(backup_status, list):
        return jsonify({
            "error": "Payload must contain 'vm_inventory' and 'backup_status' as lists"
        }), 400

    # --- Step 3: run the SAME compliance logic as before, unchanged ---
    results = check_compliance(
        vm_inventory,
        backup_status,
        now=datetime.now(),
        stale_threshold_hours=STALE_THRESHOLD_HOURS,
    )
    save_latest_result(results, checked_at=datetime.now())

    return jsonify({
        "status": "ok",
        "vm_count": len(results),
    }), 200
