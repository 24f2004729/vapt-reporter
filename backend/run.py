"""vapt_reporter / backend / run.py — Flask entry point."""
import os
from app import create_app

default_env = "production" if os.environ.get("VERCEL") else "development"
app = create_app(os.environ.get("FLASK_ENV", default_env))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
