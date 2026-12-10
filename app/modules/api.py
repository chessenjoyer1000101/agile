"""JSON REST API (integration surface for LMS, HR system, mobile clients).

All endpoints require an authenticated session. Change anticipation: a stable
JSON contract lets new clients (mobile app, LMS plug-ins) be added without
touching the web UI.
"""
from flask import Blueprint, abort, g, jsonify, request

from .. import eav
from ..auth import has_role, login_required, roles_required
from ..db import get_db, query
from ..services import teaches_section

bp = Blueprint("api", __name__, url_prefix="/api")


def rows(result):
    return [dict(r) for r in result]


@bp.route("/eav/types")
@login_required
def eav_types():
    return jsonify(rows(eav.entity_types()))


@bp.route("/eav/<type_code>/attributes")
@login_required
def eav_attributes(type_code):
    try:
        return jsonify(eav.attributes(type_code))
    except eav.EAVError:
        abort(404)


@bp.route("/eav/<type_code>/<int:entity_id>", methods=["GET", "PUT"])
@login_required
def eav_values(type_code, entity_id):
    try:
        eav.entity_type(type_code)
    except eav.EAVError:
        abort(404)
    if request.method == "PUT":
        if not has_role("registrar", "facilities", "hr"):
            abort(403)
        payload = request.get_json(force=True) or {}
        form = {eav.FORM_PREFIX + k: ("1" if v is True else "" if v is False else str(v) if v is not None else "")
                for k, v in payload.items()}
        known = {a["code"] for a in eav.attributes(type_code)}
        unknown = set(payload) - known
        if unknown:
            return jsonify({"error": f"unknown attribute(s): {', '.join(sorted(unknown))}"}), 400
        clean, errors = eav.validate(type_code, form, entity_id)
        clean = {k: v for k, v in clean.items() if k in payload}
        if errors:
            return jsonify({"errors": errors}), 400
        eav.save_values(type_code, entity_id, clean)
        get_db().commit()
    return jsonify({"entity_type": type_code, "entity_id": entity_id, "values": eav.get_values(type_code, entity_id)})


@bp.route("/eav/<type_code>/search")
@login_required
def eav_search(type_code):
    try:
        ids = eav.search(type_code, request.args["attribute"], request.args.get("op", "eq"), request.args["value"])
    except (eav.EAVError, KeyError):
        return jsonify({"error": "provide attribute, op (eq|ne|lt|le|gt|ge|like) and value"}), 400
    return jsonify({"entity_type": type_code, "entity_ids": ids})


@bp.route("/rooms/available")
@login_required
def rooms_available():
    start, end = request.args.get("start"), request.args.get("end")
    if not start or not end:
        return jsonify({"error": "start and end are required (YYYY-MM-DD HH:MM)"}), 400
    result = query("SELECT r.id, r.code, r.name, r.capacity FROM room r WHERE r.is_active = 1 AND r.capacity >= ?"
                   " AND NOT EXISTS (SELECT 1 FROM booking b WHERE b.room_id = r.id AND b.status IN ('pending','approved')"
                   " AND ? < b.end_at AND ? > b.start_at) ORDER BY r.code",
                   (request.args.get("capacity", 1, type=int), start.replace("T", " "), end.replace("T", " ")))
    return jsonify(rows(result))


@bp.route("/courses")
@login_required
def courses():
    return jsonify(rows(query("SELECT c.id, c.code, c.title, c.credits, d.code AS department FROM course c"
                              " JOIN department d ON d.id = c.department_id WHERE c.is_active = 1 ORDER BY c.code")))


@bp.route("/lms/sections/<int:section_id>/export")
@login_required
def lms_export(section_id):
    """Feed consumed by an external LMS connector (content, assessments, roster)."""
    if not teaches_section(section_id) and not has_role("registrar"):
        abort(403)
    sec = query("SELECT s.id, c.code, c.title, t.code AS term, s.section_code, s.delivery_mode FROM course_section s"
                " JOIN course c ON c.id = s.course_id JOIN term t ON t.id = s.term_id WHERE s.id = ?", (section_id,), one=True)
    if not sec:
        abort(404)
    return jsonify({
        "section": dict(sec),
        "lms": dict(query("SELECT * FROM lms_integration WHERE section_id = ?", (section_id,), one=True) or {}),
        "content": rows(query("SELECT id, title, content_type, url, body, week_no FROM learning_content WHERE section_id = ?", (section_id,))),
        "assessments": rows(query("SELECT id, title, kind, max_score, weight_percent, due_at, is_published FROM assessment WHERE section_id = ?", (section_id,))),
        "roster": rows(query("SELECT st.student_number, u.full_name, u.email FROM enrollment e JOIN student st ON st.id = e.student_id"
                             " JOIN app_user u ON u.id = st.user_id WHERE e.section_id = ? AND e.status = 'enrolled'", (section_id,))),
    })


@bp.route("/me/grades")
@roles_required("student")
def my_grades():
    if not g.get("student"):
        abort(403)
    return jsonify(rows(query(
        "SELECT c.code, a.title, a.kind, a.max_score, a.weight_percent, s.score, s.feedback FROM submission s"
        " JOIN assessment a ON a.id = s.assessment_id JOIN course_section cs ON cs.id = a.section_id JOIN course c ON c.id = cs.course_id"
        " WHERE s.student_id = ? AND a.grades_released = 1", (g.student["id"],))))


@bp.route("/announcements")
@login_required
def announcements():
    from .community import visible_announcements

    return jsonify(rows(visible_announcements()))


@bp.route("/events")
@login_required
def events():
    return jsonify(rows(query("SELECT e.id, e.title, l.label AS category, e.location, e.start_at, e.end_at, e.is_deadline FROM event e"
                              " JOIN lookup l ON l.id = e.category_id WHERE COALESCE(e.end_at, e.start_at) >= datetime('now','localtime')"
                              " ORDER BY e.start_at")))
