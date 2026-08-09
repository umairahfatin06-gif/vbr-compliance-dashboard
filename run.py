"""
Entry point. Run this file to start the local dashboard:

    python run.py

Then open http://127.0.0.1:5000 in a browser.
"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
