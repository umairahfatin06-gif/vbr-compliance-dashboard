"""
Flask application factory.

Why a "factory function" instead of just creating `app = Flask(__name__)`
at the top of a file? Because creating the app inside a function means
you can create MULTIPLE independently-configured instances of it - one
for running the real dashboard, and a separate one for tests, without
them interfering with each other. This is a standard Flask pattern,
not something specific to this project - worth knowing generally.

This file does NOT contain any routes itself. It only assembles pieces
that live elsewhere (routes registered as a "blueprint" from app/web).
"""

from flask import Flask


def create_app() -> Flask:
    """Build and configure a Flask application instance."""
    app = Flask(__name__)

    # Import here (not at the top of the file) to avoid a circular
    # import: routes.py will need to import things that depend on
    # the app existing first.
    from app.web.routes import web_blueprint
    app.register_blueprint(web_blueprint)

    return app
