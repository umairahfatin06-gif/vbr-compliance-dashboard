"""
Flask routes for the compliance dashboard.

This file is intentionally the ONLY place that knows about Flask.
It does not contain any compliance logic itself - it just calls the
compliance module and hands the result to a template.

Two separate routes, on purpose:
    GET  /            - only DISPLAYS whatever was last stored.
                         Never fetches, never runs the compliance
                         checker. Safe to load/reload as often as
                         you like - it has no side effects.
    POST /run-check    - the actual ACTION. Fetches data, runs the
                         compliance checker, and saves the result.
                         Only happens when the engineer clicks the
                         "Run Compliance Check" button.

This split matches the real workflow confirmed with the supervisor:
compliance is checked manually, once a month - not on every page
load, and not on an automatic schedule.

FETCH LAYER: run_check() below calls app.fetch.vbr_client, which
currently returns mock data internally (see that file's own
docstring/TODOs for why). This file itself has no PLACEHOLDER left
to swap - once real VBR access is confirmed, only the INSIDE of
vbr_client.py's two functions needs to change. Nothing in this file
does.
"""

from datetime import datetime

from flask import Blueprint, redirect, render_template, url_for

from app.compliance.checker import check_compliance
from app.fetch.vbr_client import get_backup_status, get_vm_inventory
from app.store import load_latest_result, save_latest_result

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


@web_blueprint.route("/run-check", methods=["POST"])
def run_check():
    """Fetch VBR data, run the compliance check, and store the result."""

    inventory = get_vm_inventory()
    statuses = get_backup_status()

    results = check_compliance(inventory, statuses, now=datetime.now())
    save_latest_result(results, checked_at=datetime.now())

    # Redirect back to the dashboard rather than rendering directly.
    # This avoids a common browser annoyance: if we rendered the
    # page directly here, refreshing the browser afterwards would
    # re-submit the POST (and re-run the check) via the browser's
    # "resend form data?" prompt. Redirecting turns the follow-up
    # into a plain GET, which is always safe to reload.
    return redirect(url_for("web.dashboard"))
