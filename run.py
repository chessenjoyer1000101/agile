"""Entry point: `python run.py` (auto-creates and seeds the database on first run)."""
import os

from app import create_app
from app.db import connect, migrate
from database.seed import seed

app = create_app()


def bootstrap():
    conn = connect(app.config["DATABASE"])
    applied = migrate(conn)
    if applied:
        print("Applied migrations:", ", ".join(applied))
    seed(conn)
    conn.close()


bootstrap()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
