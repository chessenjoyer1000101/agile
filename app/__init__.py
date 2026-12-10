"""University Management System - Flask application factory."""
import os
import sqlite3

from flask import Flask, flash, redirect, request

from . import db as dbmod


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("UMS_SECRET_KEY", "dev-change-me"),
        DATABASE=os.environ.get("UMS_DATABASE", os.path.join(app.instance_path, "ums.sqlite3")),
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)

    dbmod.init_app(app)

    from . import auth
    from .modules import admin, api, community, curriculum, facilities, main, staff

    app.before_request(auth.load_user)
    for bp in (auth.bp, main.bp, facilities.bp, curriculum.bp, staff.bp, community.bp, admin.bp, api.bp):
        app.register_blueprint(bp)

    @app.context_processor
    def inject_helpers():
        return {"has_role": auth.has_role}

    from flask import render_template

    from .eav import EAVError

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("error.html", code=403, message="You do not have permission to access this page."), 403

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.errorhandler(EAVError)
    def eav_error(exc):
        flash(str(exc), "error")
        return redirect(request.referrer or "/")

    @app.errorhandler(sqlite3.IntegrityError)
    def integrity_error(exc):
        """Business rules enforced by the database surface as friendly messages."""
        dbmod.get_db().rollback()
        msg = str(exc)
        if "UNIQUE constraint failed" in msg:
            msg = "This record already exists (duplicate value: " + msg.split(":", 1)[-1].strip() + ")."
        elif "CHECK constraint failed" in msg:
            msg = "Invalid data - a validation rule was violated (" + msg.split(":", 1)[-1].strip() + ")."
        elif "FOREIGN KEY constraint failed" in msg:
            msg = "This record is referenced by other data and cannot be changed or removed."
        if request.path.startswith("/api/"):
            return {"error": msg}, 400
        flash(msg, "error")
        return redirect(request.referrer or "/")

    @app.cli.command("init-db")
    def init_db_command():
        """Apply migrations and load demo data."""
        from database.seed import seed

        conn = dbmod.connect(app.config["DATABASE"])
        print("Applied:", dbmod.migrate(conn) or "nothing (up to date)")
        seed(conn)
        conn.close()
        print("Demo data loaded.")

    @app.cli.command("migrate")
    def migrate_command():
        """Apply pending migrations only."""
        conn = dbmod.connect(app.config["DATABASE"])
        print("Applied:", dbmod.migrate(conn) or "nothing (up to date)")
        conn.close()

    return app
