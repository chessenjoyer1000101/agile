"""Administration: users & roles, lookups, EAV attribute designer, custom
(pure EAV) entity types and records, audit log and schema status."""
import re

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .. import eav
from ..auth import hash_password, login_required, roles_required
from ..db import audit, get_db, query

bp = Blueprint("admin", __name__, url_prefix="/admin")


# =========================================================================
# Users & roles
# =========================================================================
@bp.route("/users", methods=["GET", "POST"])
@roles_required()
def users():
    db = get_db()
    if request.method == "POST":
        f = request.form
        if f.get("user_id"):
            uid = int(f["user_id"])
            if f.get("action") == "toggle_active":
                db.execute("UPDATE app_user SET is_active = 1 - is_active WHERE id = ? AND id <> ?", (uid, g.user["id"]))
            elif f.get("action") == "roles":
                db.execute("DELETE FROM user_role WHERE user_id = ?", (uid,))
                for rid in f.getlist("roles"):
                    db.execute("INSERT INTO user_role VALUES (?,?)", (uid, int(rid)))
            elif f.get("action") == "reset":
                db.execute("UPDATE app_user SET password_hash = ? WHERE id = ?", (hash_password("changeme"), uid))
                flash("Password reset to 'changeme'.", "success")
            audit(f.get("action"), "app_user", uid)
        else:
            uid = db.execute("INSERT INTO app_user(username, password_hash, full_name, email, phone) VALUES (?,?,?,?,?)",
                             (f["username"].strip(), hash_password(f.get("password") or "changeme"), f["full_name"].strip(),
                              f["email"].strip(), f.get("phone"))).lastrowid
            for rid in f.getlist("roles"):
                db.execute("INSERT INTO user_role VALUES (?,?)", (uid, int(rid)))
            audit("create", "app_user", uid)
            flash("User created.", "success")
        db.commit()
        return redirect(url_for("admin.users"))
    rows = query("SELECT u.*, GROUP_CONCAT(r.code, ',') AS roles FROM app_user u LEFT JOIN user_role ur ON ur.user_id = u.id"
                 " LEFT JOIN role r ON r.id = ur.role_id GROUP BY u.id ORDER BY u.full_name")
    return render_template("admin/users.html", rows=rows, roles=query("SELECT * FROM role ORDER BY name"))


# =========================================================================
# Lookups (admin-extensible code lists)
# =========================================================================
@bp.route("/lookups", methods=["GET", "POST"])
@roles_required()
def lookups():
    db = get_db()
    if request.method == "POST":
        f = request.form
        if f.get("toggle"):
            db.execute("UPDATE lookup SET is_active = 1 - is_active WHERE id = ?", (int(f["toggle"]),))
        else:
            code = re.sub(r"[^a-z0-9_]+", "_", f["label"].strip().lower()).strip("_")
            db.execute("INSERT INTO lookup(category, code, label, sort_order) VALUES (?,?,?,"
                       " (SELECT COALESCE(MAX(sort_order),0)+1 FROM lookup WHERE category = ?))",
                       (f["category"], f.get("code") or code, f["label"].strip(), f["category"]))
        db.commit()
        return redirect(url_for("admin.lookups"))
    rows = query("SELECT * FROM lookup ORDER BY category, sort_order")
    cats = {}
    for r in rows:
        cats.setdefault(r["category"], []).append(r)
    return render_template("admin/lookups.html", cats=cats)


# =========================================================================
# EAV designer
# =========================================================================
@bp.route("/eav", methods=["GET", "POST"])
@roles_required()
def eav_types():
    if request.method == "POST":
        f = request.form
        code = f["code"].strip().lower()
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,39}", code):
            flash("Code must be lower_snake_case.", "error")
        else:
            db = get_db()
            db.execute("INSERT INTO eav_entity_type(code, name, storage, description) VALUES (?,?,'eav',?)",
                       (code, f["name"].strip(), f.get("description")))
            audit("create", "eav_entity_type", None, code)
            db.commit()
            flash(f"Entity type '{f['name']}' created - now add its attributes. No database change was needed.", "success")
            return redirect(url_for("admin.eav_attributes", type_code=code))
    return render_template("admin/eav_types.html", types=eav.entity_types())


@bp.route("/eav/<type_code>", methods=["GET", "POST"])
@roles_required()
def eav_attributes(type_code):
    try:
        et = eav.entity_type(type_code)
    except eav.EAVError:
        abort(404)
    db = get_db()
    if request.method == "POST":
        f = request.form
        action = f.get("action", "create")
        if action == "create":
            try:
                eav.define_attribute(
                    type_code, f["code"].strip().lower(), f["label"].strip(), f["frontend_input"],
                    is_required=f.get("is_required"), is_unique=f.get("is_unique"), is_visible_in_list=f.get("is_visible_in_list"),
                    is_searchable=bool(f.get("is_searchable")), validation_regex=f.get("validation_regex"),
                    min_value=float(f["min_value"]) if f.get("min_value") else None,
                    max_value=float(f["max_value"]) if f.get("max_value") else None,
                    help_text=f.get("help_text"), sort_order=f.get("sort_order"),
                    options=(f.get("options") or "").split(","))
                audit("create", "eav_attribute", None, f"{type_code}.{f['code']}")
                db.commit()
                flash(f"Attribute '{f['label']}' added to {et['name']}. It is live immediately - no migration needed.", "success")
            except eav.EAVError as exc:
                flash(str(exc), "error")
        elif action == "update":
            db.execute("UPDATE eav_attribute SET label=?, is_required=?, is_visible_in_list=?, is_active=?, help_text=?, sort_order=?"
                       " WHERE id=? AND entity_type_id=?",
                       (f["label"].strip(), 1 if f.get("is_required") else 0, 1 if f.get("is_visible_in_list") else 0,
                        1 if f.get("is_active") else 0, f.get("help_text"), int(f.get("sort_order") or 0), int(f["attr_id"]), et["id"]))
            db.commit()
            flash("Attribute updated.", "success")
        elif action == "add_option":
            label = f["option_label"].strip()
            db.execute("INSERT INTO eav_attribute_option(attribute_id, code, label, sort_order) VALUES (?,?,?,"
                       " (SELECT COALESCE(MAX(sort_order),0)+1 FROM eav_attribute_option WHERE attribute_id = ?))",
                       (int(f["attr_id"]), re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_"), label, int(f["attr_id"])))
            db.commit()
        elif action == "delete":
            used = query("SELECT COUNT(*) c FROM v_eav_value WHERE attribute_id = ?", (int(f["attr_id"]),), one=True)["c"]
            if used:
                flash(f"Attribute has {used} stored value(s); deactivate it instead to keep history.", "error")
            else:
                db.execute("DELETE FROM eav_attribute WHERE id = ? AND entity_type_id = ?", (int(f["attr_id"]), et["id"]))
                db.commit()
        return redirect(url_for("admin.eav_attributes", type_code=type_code))
    attrs = eav.attributes(type_code, active_only=False)
    usage = {r["attribute_id"]: r["c"] for r in query(
        "SELECT attribute_id, COUNT(*) c FROM v_eav_value WHERE entity_type = ? GROUP BY attribute_id", (type_code,))}
    return render_template("admin/eav_attributes.html", et=et, attrs=attrs, usage=usage, inputs=list(eav.INPUT_TO_BACKEND))


# =========================================================================
# Custom (pure EAV) entities - generic CRUD driven entirely by metadata
# =========================================================================
@bp.route("/records/<type_code>")
@login_required
def records(type_code):
    try:
        et = eav.entity_type(type_code)
    except eav.EAVError:
        abort(404)
    if et["storage"] != "eav":
        abort(404)
    filter_ids = None
    if request.args.get("attr") and request.args.get("val") not in (None, ""):
        try:
            filter_ids = set(eav.search(type_code, request.args["attr"], request.args.get("op", "eq"), request.args["val"]))
        except eav.EAVError as exc:
            flash(str(exc), "error")
    attrs, data = eav.list_entities(type_code, filter_ids)
    return render_template("admin/records.html", et=et, attrs=attrs, data=data)


@bp.route("/records/<type_code>/new", methods=["GET", "POST"])
@bp.route("/records/<type_code>/<int:entity_id>", methods=["GET", "POST"])
@roles_required("registrar", "facilities", "hr")
def record_form(type_code, entity_id=None):
    try:
        et = eav.entity_type(type_code)
    except eav.EAVError:
        abort(404)
    if et["storage"] != "eav":
        abort(404)
    errors = {}
    if request.method == "POST":
        if request.form.get("action") == "delete" and entity_id:
            eav.delete_entity(type_code, entity_id)
            get_db().commit()
            flash("Record deleted.", "success")
            return redirect(url_for("admin.records", type_code=type_code))
        clean, errors = eav.validate(type_code, request.form, entity_id)
        if not errors:
            if entity_id is None:
                entity_id = eav.create_entity(type_code, g.user["id"])
            eav.save_values(type_code, entity_id, clean)
            get_db().commit()
            flash("Record saved.", "success")
            return redirect(url_for("admin.records", type_code=type_code))
    return render_template("admin/record_form.html", et=et, entity_id=entity_id, errors=errors, attrs=eav.attributes(type_code),
                           values=eav.get_values(type_code, entity_id) if entity_id else {},
                           history=eav.history(type_code, entity_id) if entity_id else [])


# =========================================================================
# Audit & schema
# =========================================================================
@bp.route("/audit")
@roles_required()
def audit_log():
    return render_template("admin/audit.html", rows=query(
        "SELECT a.*, u.full_name FROM audit_log a LEFT JOIN app_user u ON u.id = a.user_id ORDER BY a.id DESC LIMIT 300"))


@bp.route("/schema")
@roles_required()
def schema():
    tables = query("SELECT name, type FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' ORDER BY type, name")
    counts = {}
    for t in tables:
        if t["type"] == "table":
            counts[t["name"]] = get_db().execute(f'SELECT COUNT(*) FROM "{t["name"]}"').fetchone()[0]
    return render_template("admin/schema.html", tables=tables, counts=counts,
                           migrations=query("SELECT * FROM schema_migration ORDER BY version"),
                           triggers=query("SELECT name, tbl_name FROM sqlite_master WHERE type = 'trigger' ORDER BY tbl_name, name"))
