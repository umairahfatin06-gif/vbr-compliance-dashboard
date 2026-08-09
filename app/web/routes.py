"""
Flask routes for the compliance dashboard.

This file is intentionally the ONLY place that knows about Flask.
It does not contain any compliance logic itself - it just calls the
compliance module and hands the result to a template.

IMPORTANT - current placeholder behaviour:
Since real VBR/TestPod access isn't available yet, this route uses
the mock data from tests/fixtures/mock_vbr_data.py directly, instead
of calling a real fetch module. That import is clearly marked below.
When the real fetch module exists, ONLY the two lines marked
"PLACEHOLDER" change - nothing else in this file needs to change.
"""

from datetime import datetime

from flask import Blueprint, render_template

from app.compliance.checker import check_compliance

# PLACEHOLDER: replace this import with the real fetch module later,
# e.g. `from app.fetch.vbr_client import get_vm_inventory, get_backup_status`
from tests.fixtures.mock_vbr_data import backup_status, vm_inventory

web_blueprint = Blueprint(
    "web", __name__,
    template_folder="templates",
    static_folder="static",
)


@web_blueprint.route("/")
def dashboard():
    """Render the compliance dashboard as an HTML page."""

    # PLACEHOLDER: these two variables should eventually come from
    # the real fetch module instead of the mock fixture import above.
    inventory = vm_inventory
    statuses = backup_status

    results = check_compliance(inventory, statuses, now=datetime.now())

    return render_template("dashboard.html", results=results)
