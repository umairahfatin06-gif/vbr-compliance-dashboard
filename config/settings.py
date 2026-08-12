"""
Project settings, loaded from environment variables.

Why environment variables instead of hardcoding values here?
INGEST_SECRET is a real secret - the shared key that proves an
incoming /ingest request genuinely came from the VBR server's
PowerShell script, not from anyone else who found the URL.
Secrets must never be committed to git (see .gitignore's .env
entry) - they belong in a local .env file on each machine that
actually needs them, not in source code that gets pushed to GitHub.
"""

import os

from dotenv import load_dotenv

# Load variables from a local .env file (if one exists) into the
# environment, before reading them below. Without this line, a
# .env file would just sit there unused - os.environ only sees
# variables that were actually loaded, either by this, or by the
# OS/terminal itself.
load_dotenv()

# The shared secret PowerShell must send in the X-Ingest-Key header.
# In production this MUST be set via a real environment variable or
# .env file - the fallback default below is only so the app doesn't
# crash immediately during local development before that's set up.
INGEST_SECRET = os.environ.get("INGEST_SECRET", "dev-secret-change-me")

# How old a successful backup can be before it's considered stale.
# Matches the placeholder used in app/compliance/checker.py.
STALE_THRESHOLD_HOURS = int(os.environ.get("STALE_THRESHOLD_HOURS", "24"))
