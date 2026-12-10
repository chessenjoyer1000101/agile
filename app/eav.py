"""EAV (Entity-Attribute-Value) service.

Gives every module the ability to attach admin-defined attributes to its
entities (hybrid storage) and lets administrators create completely new
entity types that have no physical table at all (pure EAV storage).

Public API
----------
entity_type(code)                    -> row
attributes(type_code, active_only)   -> list of attribute rows (+ options)
get_values(type_code, entity_id)     -> {code: python value}
get_display(type_code, entity_id)    -> [(label, display text)]
validate(type_code, form)            -> (clean dict, errors dict)
save_values(type_code, entity_id, clean)
search(type_code, attribute_code, op, value) -> [entity_id]
create_entity(type_code, user_id) / list_entities(type_code)
"""
import re
from datetime import datetime

from .db import get_db

VALUE_TABLES = {
    "varchar": "eav_value_varchar",
    "text": "eav_value_text",
    "int": "eav_value_int",
    "decimal": "eav_value_decimal",
    "datetime": "eav_value_datetime",
}

INPUT_TO_BACKEND = {
    "text": "varchar", "email": "varchar", "url": "varchar",
    "textarea": "text",
    "number": "int", "boolean": "int", "select": "int",
    "decimal": "decimal",
    "date": "datetime", "datetime": "datetime",
}

FORM_PREFIX = "eav__"
SEARCH_OPS = {"eq": "=", "ne": "<>", "lt": "<", "le": "<=", "gt": ">", "ge": ">=", "like": "LIKE"}


class EAVError(ValueError):
    pass


# ---------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------
def entity_type(code):
    row = get_db().execute("SELECT * FROM eav_entity_type WHERE code = ?", (code,)).fetchone()
    if row is None:
        raise EAVError(f"Unknown entity type '{code}'")
    return row


def entity_types():
    return get_db().execute(
        "SELECT t.*, (SELECT COUNT(*) FROM eav_attribute a WHERE a.entity_type_id = t.id) AS attr_count,"
        " (SELECT COUNT(*) FROM eav_entity e WHERE e.entity_type_id = t.id AND e.deleted_at IS NULL) AS entity_count"
        " FROM eav_entity_type t ORDER BY t.storage DESC, t.name"
    ).fetchall()


def attributes(type_code, active_only=True):
    db = get_db()
    sql = (
        "SELECT a.*, g.name AS group_name FROM eav_attribute a"
        " JOIN eav_entity_type t ON t.id = a.entity_type_id"
        " LEFT JOIN eav_attribute_group g ON g.id = a.group_id"
        " WHERE t.code = ?" + (" AND a.is_active = 1" if active_only else "") +
        " ORDER BY a.sort_order, a.label"
    )
    result = []
    for row in db.execute(sql, (type_code,)).fetchall():
        attr = dict(row)
        attr["options"] = [dict(o) for o in db.execute(
            "SELECT id, code, label FROM eav_attribute_option WHERE attribute_id = ? ORDER BY sort_order, label",
            (row["id"],)).fetchall()] if row["frontend_input"] == "select" else []
        result.append(attr)
    return result


def define_attribute(type_code, code, label, frontend_input, **opts):
    """Create a new attribute at runtime - no schema change required."""
    if frontend_input not in INPUT_TO_BACKEND:
        raise EAVError(f"Unsupported input type '{frontend_input}'")
    if not re.fullmatch(r"[a-z][a-z0-9_]{1,39}", code or ""):
        raise EAVError("Attribute code must be lower_snake_case (2-40 chars)")
    et = entity_type(type_code)
    cur = get_db().execute(
        "INSERT INTO eav_attribute (entity_type_id, code, label, backend_type, frontend_input, is_required,"
        " is_unique, is_searchable, is_visible_in_list, default_value, validation_regex, min_value, max_value,"
        " help_text, sort_order) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (et["id"], code, label, INPUT_TO_BACKEND[frontend_input], frontend_input,
         int(bool(opts.get("is_required"))), int(bool(opts.get("is_unique"))),
         int(opts.get("is_searchable", True)), int(bool(opts.get("is_visible_in_list"))),
         opts.get("default_value") or None, opts.get("validation_regex") or None,
         opts.get("min_value"), opts.get("max_value"), opts.get("help_text") or None,
         int(opts.get("sort_order") or 0)),
    )
    attr_id = cur.lastrowid
    for i, opt in enumerate(opts.get("options") or [], start=1):
        opt = opt.strip()
        if opt:
            get_db().execute(
                "INSERT INTO eav_attribute_option(attribute_id, code, label, sort_order) VALUES (?,?,?,?)",
                (attr_id, re.sub(r"[^a-z0-9]+", "_", opt.lower()).strip("_") or f"opt{i}", opt, i))
    return attr_id


# ---------------------------------------------------------------------------
# Reading values
# ---------------------------------------------------------------------------
def _convert_out(attr, raw):
    if raw is None:
        return None
    if attr["frontend_input"] == "boolean":
        return bool(raw)
    if attr["frontend_input"] == "date":
        return str(raw)[:10]
    return raw


def get_values(type_code, entity_id):
    db = get_db()
    values = {}
    for attr in attributes(type_code, active_only=False):
        row = db.execute(
            f"SELECT value FROM {VALUE_TABLES[attr['backend_type']]} WHERE attribute_id = ? AND entity_id = ?",
            (attr["id"], entity_id)).fetchone()
        values[attr["code"]] = _convert_out(attr, row["value"]) if row else None
    return values


def display_value(attr, value):
    if value is None or value == "":
        return ""
    if attr["frontend_input"] == "boolean":
        return "Yes" if value else "No"
    if attr["frontend_input"] == "select":
        for o in attr["options"]:
            if o["id"] == value:
                return o["label"]
        return ""
    return str(value)


def get_display(type_code, entity_id, list_only=False):
    vals = get_values(type_code, entity_id)
    out = []
    for attr in attributes(type_code):
        if list_only and not attr["is_visible_in_list"]:
            continue
        out.append((attr["label"], display_value(attr, vals.get(attr["code"]))))
    return out


def bulk_display(type_code, entity_ids):
    """{entity_id: {attribute_code: display}} for the list-visible attributes (one query per type table)."""
    attrs = [a for a in attributes(type_code) if a["is_visible_in_list"]]
    result = {eid: {} for eid in entity_ids}
    if not attrs or not entity_ids:
        return attrs, result
    db = get_db()
    marks = ",".join("?" * len(entity_ids))
    for attr in attrs:
        rows = db.execute(
            f"SELECT entity_id, value FROM {VALUE_TABLES[attr['backend_type']]}"
            f" WHERE attribute_id = ? AND entity_id IN ({marks})", (attr["id"], *entity_ids)).fetchall()
        for r in rows:
            result[r["entity_id"]][attr["code"]] = display_value(attr, _convert_out(attr, r["value"]))
    return attrs, result


# ---------------------------------------------------------------------------
# Validation & writing
# ---------------------------------------------------------------------------
def _parse(attr, raw):
    """Convert a raw form string into the typed python value (or raise EAVError)."""
    fi = attr["frontend_input"]
    if fi == "boolean":
        return 1 if str(raw).lower() in ("1", "on", "true", "yes") else 0
    raw = (raw or "").strip()
    if raw == "":
        return None
    if fi == "number":
        try:
            value = int(raw)
        except ValueError:
            raise EAVError("must be a whole number")
    elif fi == "decimal":
        try:
            value = float(raw)
        except ValueError:
            raise EAVError("must be a number")
    elif fi == "select":
        try:
            value = int(raw)
        except ValueError:
            raise EAVError("invalid option")
        if value not in {o["id"] for o in attr["options"]}:
            raise EAVError("invalid option")
    elif fi == "date":
        try:
            value = datetime.strptime(raw, "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            raise EAVError("must be a date (YYYY-MM-DD)")
    elif fi == "datetime":
        try:
            value = datetime.fromisoformat(raw).strftime("%Y-%m-%d %H:%M")
        except ValueError:
            raise EAVError("must be a date and time")
    elif fi == "email":
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", raw):
            raise EAVError("must be a valid e-mail address")
        value = raw
    elif fi == "url":
        if not re.match(r"https?://", raw):
            raise EAVError("must start with http:// or https://")
        value = raw
    else:
        value = raw
        if fi == "text" and len(value) > 255:
            raise EAVError("must be at most 255 characters")

    if fi in ("number", "decimal"):
        if attr["min_value"] is not None and value < attr["min_value"]:
            raise EAVError(f"must be >= {attr['min_value']:g}")
        if attr["max_value"] is not None and value > attr["max_value"]:
            raise EAVError(f"must be <= {attr['max_value']:g}")
    if attr["validation_regex"] and isinstance(value, str) and not re.fullmatch(attr["validation_regex"], value):
        raise EAVError("has an invalid format" + (f" ({attr['help_text']})" if attr["help_text"] else ""))
    return value


def validate(type_code, form, entity_id=None):
    """Validate submitted form data (keys prefixed with eav__). Returns (clean, errors)."""
    clean, errors = {}, {}
    db = get_db()
    for attr in attributes(type_code):
        key = FORM_PREFIX + attr["code"]
        if attr["frontend_input"] != "boolean" and key not in form:
            continue
        try:
            value = _parse(attr, form.get(key))
        except EAVError as exc:
            errors[attr["code"]] = f"{attr['label']} {exc}"
            continue
        if value is None and attr["is_required"]:
            errors[attr["code"]] = f"{attr['label']} is required"
            continue
        if value is not None and attr["is_unique"]:
            dup = db.execute(
                f"SELECT 1 FROM {VALUE_TABLES[attr['backend_type']]} WHERE attribute_id = ? AND value = ?"
                " AND entity_id <> ?", (attr["id"], value, entity_id or -1)).fetchone()
            if dup:
                errors[attr["code"]] = f"{attr['label']} '{value}' is already used"
                continue
        clean[attr["code"]] = value
    return clean, errors


def save_values(type_code, entity_id, clean):
    """Upsert typed values; None deletes the value."""
    db = get_db()
    by_code = {a["code"]: a for a in attributes(type_code, active_only=False)}
    for code, value in clean.items():
        attr = by_code.get(code)
        if attr is None:
            raise EAVError(f"Unknown attribute '{code}' for '{type_code}'")
        table = VALUE_TABLES[attr["backend_type"]]
        if value is None:
            db.execute(f"DELETE FROM {table} WHERE attribute_id = ? AND entity_id = ?", (attr["id"], entity_id))
        else:
            db.execute(
                f"INSERT INTO {table}(attribute_id, entity_id, value) VALUES (?,?,?)"
                " ON CONFLICT(attribute_id, entity_id) DO UPDATE SET value = excluded.value,"
                " updated_at = datetime('now')", (attr["id"], entity_id, value))


def set_value(type_code, entity_id, code, raw):
    """Convenience: validate + save a single attribute from a raw string."""
    attr = next((a for a in attributes(type_code) if a["code"] == code), None)
    if attr is None:
        raise EAVError(f"Unknown attribute '{code}'")
    if attr["frontend_input"] == "select" and not str(raw).isdigit():
        match = [o["id"] for o in attr["options"] if o["code"] == raw or o["label"] == raw]
        raw = match[0] if match else raw
    save_values(type_code, entity_id, {code: _parse(attr, str(raw))})


def history(type_code, entity_id):
    return get_db().execute(
        "SELECT h.*, a.label FROM eav_value_history h JOIN eav_attribute a ON a.id = h.attribute_id"
        " JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = ? AND h.entity_id = ?"
        " ORDER BY h.id DESC", (type_code, entity_id)).fetchall()


# ---------------------------------------------------------------------------
# Searching (attribute-based filtering of entities)
# ---------------------------------------------------------------------------
def search(type_code, attribute_code, op, value):
    attr = next((a for a in attributes(type_code) if a["code"] == attribute_code), None)
    if attr is None or op not in SEARCH_OPS:
        raise EAVError("invalid search")
    if op == "like":
        typed = f"%{value}%"
    else:
        typed = _parse(attr, value) if attr["frontend_input"] != "boolean" else (
            1 if str(value).lower() in ("1", "yes", "true", "on") else 0)
    rows = get_db().execute(
        f"SELECT entity_id FROM {VALUE_TABLES[attr['backend_type']]} WHERE attribute_id = ? AND value {SEARCH_OPS[op]} ?",
        (attr["id"], typed)).fetchall()
    return [r["entity_id"] for r in rows]


# ---------------------------------------------------------------------------
# Pure EAV entities
# ---------------------------------------------------------------------------
def create_entity(type_code, user_id=None):
    et = entity_type(type_code)
    if et["storage"] != "eav":
        raise EAVError("Only pure EAV entity types can be created generically")
    return get_db().execute(
        "INSERT INTO eav_entity(entity_type_id, created_by) VALUES (?, ?)", (et["id"], user_id)).lastrowid


def list_entities(type_code, filter_ids=None):
    et = entity_type(type_code)
    rows = get_db().execute(
        "SELECT id, created_at FROM eav_entity WHERE entity_type_id = ? AND deleted_at IS NULL ORDER BY id",
        (et["id"],)).fetchall()
    ids = [r["id"] for r in rows if filter_ids is None or r["id"] in filter_ids]
    attrs = attributes(type_code)
    data = []
    for eid in ids:
        vals = get_values(type_code, eid)
        data.append({"id": eid, "values": {a["code"]: display_value(a, vals.get(a["code"])) for a in attrs}})
    return attrs, data


def delete_entity(type_code, entity_id):
    et = entity_type(type_code)
    get_db().execute("DELETE FROM eav_entity WHERE id = ? AND entity_type_id = ?", (entity_id, et["id"]))
