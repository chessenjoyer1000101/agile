"""Database access layer: connection handling and versioned migrations.

Change anticipation: the schema evolves through numbered, append-only SQL
migrations (database/migrations/NNN_name.sql). Each migration is applied
exactly once and recorded in `schema_migration`, so every environment can be
upgraded safely without losing data.
"""
import os
import sqlite3

from flask import current_app, g

MIGRATIONS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "database", "migrations")


def connect(path):
    conn = sqlite3.connect(path, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, args=(), one=False):
    cur = get_db().execute(sql, args)
    rows = cur.fetchall()
    cur.close()
    return (rows[0] if rows else None) if one else rows


def execute(sql, args=()):
    db = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur.lastrowid


def migrate(conn):
    """Apply all pending migrations in order. Returns the list applied."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migration ("
        " version TEXT PRIMARY KEY, applied_at TEXT NOT NULL DEFAULT (datetime('now')))"
    )
    done = {r[0] for r in conn.execute("SELECT version FROM schema_migration")}
    applied = []
    for name in sorted(os.listdir(MIGRATIONS_DIR)):
        if not name.endswith(".sql") or name in done:
            continue
        with open(os.path.join(MIGRATIONS_DIR, name), encoding="utf-8") as fh:
            sql = fh.read()
        try:
            conn.executescript("BEGIN;\n" + sql + "\nCOMMIT;")
        except sqlite3.Error:
            conn.rollback()
            raise
        conn.execute("INSERT INTO schema_migration(version) VALUES (?)", (name,))
        conn.commit()
        applied.append(name)
    return applied


def lookup_options(category):
    return query(
        "SELECT id, code, label FROM lookup WHERE category = ? AND is_active = 1 ORDER BY sort_order, label",
        (category,),
    )


def lookup_id(category, code):
    row = query("SELECT id FROM lookup WHERE category = ? AND code = ?", (category, code), one=True)
    return row["id"] if row else None


def audit(action, entity_type, entity_id=None, details=None):
    from flask import session

    get_db().execute(
        "INSERT INTO audit_log(user_id, action, entity_type, entity_id, details) VALUES (?,?,?,?,?)",
        (session.get("user_id"), action, entity_type, entity_id, details),
    )


def notify(user_id, title, link=None):
    get_db().execute("INSERT INTO notification(user_id, title, link) VALUES (?,?,?)", (user_id, title, link))


def init_app(app):
    app.teardown_appcontext(close_db)
