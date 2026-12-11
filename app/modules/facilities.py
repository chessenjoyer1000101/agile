"""Facilities module (Sprint 1).

* Classroom & laboratory management: rooms, availability search, bookings
  (single + weekly recurring), approval workflow, maintenance reporting.
* Administrative office automation: student records, transcripts,
  transcript requests, online admission applications and decisions.
* Resource allocation: equipment / licences allocated to departments,
  staff or students with stock control.
"""
import uuid
from datetime import datetime, timedelta

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .. import eav
from ..auth import has_role, hash_password, login_required, roles_required
from ..db import audit, get_db, lookup_id, lookup_options, notify, query
from ..services import can_view_student, transcript

bp = Blueprint("facilities", __name__, url_prefix="/facilities")


def _dt(value):
    """HTML datetime-local -> 'YYYY-MM-DD HH:MM'."""
    return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M")


# =========================================================================
# Rooms
# =========================================================================
@bp.route("/rooms")
@login_required
def rooms():
    args = request.args
    sql = ("SELECT r.*, b.name AS building, l.label AS room_type, d.code AS dept FROM room r"
           " JOIN building b ON b.id = r.building_id JOIN lookup l ON l.id = r.room_type_id"
           " LEFT JOIN department d ON d.id = r.department_id WHERE 1=1")
    params = []
    if args.get("type"):
        sql += " AND r.room_type_id = ?"
        params.append(args["type"])
    if args.get("min_capacity"):
        sql += " AND r.capacity >= ?"
        params.append(int(args["min_capacity"]))
    free_from, free_to = args.get("free_from"), args.get("free_to")
    if free_from and free_to:
        sql += (" AND r.is_active = 1 AND NOT EXISTS (SELECT 1 FROM booking bk WHERE bk.room_id = r.id"
                " AND bk.status IN ('pending','approved') AND ? < bk.end_at AND ? > bk.start_at)")
        params += [_dt(free_from), _dt(free_to)]
    rows = query(sql + " ORDER BY b.name, r.code", params)
    # EAV filter (e.g. has_smart_board = yes)
    if args.get("attr") and args.get("val") not in (None, ""):
        try:
            ids = set(eav.search("room", args["attr"], args.get("op", "eq"), args["val"]))
            rows = [r for r in rows if r["id"] in ids]
        except eav.EAVError as exc:
            flash(str(exc), "error")
    attrs, extra = eav.bulk_display("room", [r["id"] for r in rows])
    return render_template("facilities/rooms.html", rows=rows, attrs=attrs, extra=extra,
                           types=lookup_options("room_type"), searchable=eav.attributes("room"))


@bp.route("/rooms/new", methods=["GET", "POST"])
@bp.route("/rooms/<int:room_id>/edit", methods=["GET", "POST"])
@roles_required("facilities")
def room_form(room_id=None):
    room = query("SELECT * FROM room WHERE id = ?", (room_id,), one=True) if room_id else None
    errors = {}
    if request.method == "POST":
        f = request.form
        clean, errors = eav.validate("room", f, room_id)
        if not errors:
            db = get_db()
            vals = (f["building_id"], f["code"].strip(), f["name"].strip(), f["room_type_id"], int(f["capacity"]),
                    f.get("department_id") or None, 1 if f.get("is_active") else 0)
            if room:
                db.execute("UPDATE room SET building_id=?, code=?, name=?, room_type_id=?, capacity=?, department_id=?,"
                           " is_active=? WHERE id=?", (*vals, room_id))
            else:
                room_id = db.execute("INSERT INTO room(building_id, code, name, room_type_id, capacity, department_id,"
                                     " is_active) VALUES (?,?,?,?,?,?,?)", vals).lastrowid
            eav.save_values("room", room_id, clean)
            audit("save", "room", room_id)
            db.commit()
            flash("Room saved.", "success")
            return redirect(url_for("facilities.room_detail", room_id=room_id))
    return render_template("facilities/room_form.html", room=room, errors=errors,
                           attrs=eav.attributes("room"), values=eav.get_values("room", room_id) if room_id else {},
                           buildings=query("SELECT * FROM building ORDER BY name"), types=lookup_options("room_type"),
                           departments=query("SELECT * FROM department WHERE is_active=1 ORDER BY name"))


@bp.route("/rooms/<int:room_id>")
@login_required
def room_detail(room_id):
    room = query("SELECT r.*, b.name AS building, l.label AS room_type, d.name AS dept FROM room r"
                 " JOIN building b ON b.id = r.building_id JOIN lookup l ON l.id = r.room_type_id"
                 " LEFT JOIN department d ON d.id = r.department_id WHERE r.id = ?", (room_id,), one=True)
    if not room:
        abort(404)
    bookings = query("SELECT bk.*, u.full_name, l.label AS purpose FROM booking bk JOIN app_user u ON u.id = bk.booked_by"
                     " JOIN lookup l ON l.id = bk.purpose_id WHERE bk.room_id = ? AND bk.end_at >= datetime('now', '-1 day')"
                     " AND bk.status IN ('pending','approved') ORDER BY bk.start_at", (room_id,))
    issues = query("SELECT m.*, u.full_name FROM maintenance_request m JOIN app_user u ON u.id = m.reported_by"
                   " WHERE m.room_id = ? ORDER BY m.id DESC", (room_id,))
    sections = query("SELECT c.code, s.section_code, s.schedule FROM course_section s JOIN course c ON c.id = s.course_id"
                     " WHERE s.room_id = ?", (room_id,))
    return render_template("facilities/room_detail.html", room=room, bookings=bookings, issues=issues, sections=sections,
                           extra=eav.get_display("room", room_id), history=eav.history("room", room_id))


@bp.route("/usage")
@roles_required("facilities")
def usage():
    """Room & lab usage report: approved booked hours vs. teaching hours available (Mon-Fri 08:00-20:00)."""
    today = datetime.now().date()
    try:
        start = datetime.fromisoformat(request.args.get("from") or str(today - timedelta(days=30))).date()
        end = datetime.fromisoformat(request.args.get("to") or str(today + timedelta(days=30))).date()
    except ValueError:
        flash("Invalid date range.", "error")
        return redirect(url_for("facilities.usage"))
    if end < start:
        start, end = end, start
    lo, hi = f"{start} 00:00", f"{end + timedelta(days=1)} 00:00"
    weekdays = sum(1 for i in range((end - start).days + 1) if (start + timedelta(days=i)).weekday() < 5)
    available = weekdays * 12.0
    rows = query(
        "SELECT r.id, r.code, r.name, r.capacity, l.label AS room_type, b.name AS building,"
        " COUNT(bk.id) AS bookings,"
        " COALESCE(SUM((julianday(MIN(bk.end_at, ?)) - julianday(MAX(bk.start_at, ?))) * 24), 0) AS hours,"
        " COALESCE(AVG(bk.attendees * 1.0 / r.capacity), 0) AS occupancy,"
        " (SELECT COUNT(*) FROM maintenance_request m WHERE m.room_id = r.id AND m.status NOT IN ('resolved','closed')) AS open_issues"
        " FROM room r JOIN lookup l ON l.id = r.room_type_id JOIN building b ON b.id = r.building_id"
        " LEFT JOIN booking bk ON bk.room_id = r.id AND bk.status = 'approved' AND bk.start_at < ? AND bk.end_at > ?"
        " WHERE r.is_active = 1 GROUP BY r.id ORDER BY hours DESC, r.code", (hi, lo, hi, lo))
    purposes = query(
        "SELECT l.label, COUNT(*) AS n, SUM((julianday(MIN(bk.end_at, ?)) - julianday(MAX(bk.start_at, ?))) * 24) AS hours"
        " FROM booking bk JOIN lookup l ON l.id = bk.purpose_id WHERE bk.status = 'approved' AND bk.start_at < ? AND bk.end_at > ?"
        " GROUP BY l.label ORDER BY hours DESC", (hi, lo, hi, lo))
    total = sum(r["hours"] for r in rows)
    return render_template("facilities/usage.html", rows=rows, purposes=purposes, start=start, end=end,
                           available=available, total=total)


# =========================================================================
# Bookings
# =========================================================================
@bp.route("/bookings")
@login_required
def bookings():
    sql = ("SELECT bk.*, r.code AS room_code, r.name AS room_name, u.full_name, l.label AS purpose FROM booking bk"
           " JOIN room r ON r.id = bk.room_id JOIN app_user u ON u.id = bk.booked_by JOIN lookup l ON l.id = bk.purpose_id")
    params = []
    if not has_role("facilities"):
        sql += " WHERE bk.booked_by = ?"
        params.append(g.user["id"])
    status = request.args.get("status")
    if status:
        sql += (" AND" if params else " WHERE") + " bk.status = ?"
        params.append(status)
    return render_template("facilities/bookings.html", rows=query(sql + " ORDER BY bk.start_at DESC", params))


@bp.route("/bookings/new", methods=["GET", "POST"])
@roles_required("professor", "ta", "registrar", "facilities", "hr", "student")
def booking_new():
    if request.method == "POST":
        f = request.form
        start, end = datetime.fromisoformat(f["start_at"]), datetime.fromisoformat(f["end_at"])
        repeat = max(1, min(int(f.get("repeat_weeks") or 1), 16))
        group = uuid.uuid4().hex[:8] if repeat > 1 else None
        # staff bookings for classes are auto-approved; everything else waits for facilities
        auto = has_role("facilities") or (g.get("staff") and lookup_id("booking_purpose", "class") == int(f["purpose_id"]))
        db = get_db()
        for week in range(repeat):
            delta = timedelta(weeks=week)
            db.execute("INSERT INTO booking(room_id, booked_by, title, purpose_id, start_at, end_at, attendees, status,"
                       " recurrence_group) VALUES (?,?,?,?,?,?,?,?,?)",
                       (f["room_id"], g.user["id"], f["title"].strip(), f["purpose_id"],
                        (start + delta).strftime("%Y-%m-%d %H:%M"), (end + delta).strftime("%Y-%m-%d %H:%M"),
                        int(f.get("attendees") or 1), "approved" if auto else "pending", group))
        audit("create", "booking", None, f"{repeat} occurrence(s)")
        db.commit()
        flash(f"Booking request saved ({repeat} occurrence{'s' if repeat > 1 else ''}).", "success")
        return redirect(url_for("facilities.bookings"))
    return render_template("facilities/booking_form.html",
                           rooms=query("SELECT r.id, r.code, r.name, r.capacity FROM room r WHERE r.is_active = 1 ORDER BY r.code"),
                           purposes=lookup_options("booking_purpose"), room_id=request.args.get("room_id", type=int))


@bp.route("/bookings/<int:booking_id>/status", methods=["POST"])
@login_required
def booking_status(booking_id):
    bk = query("SELECT * FROM booking WHERE id = ?", (booking_id,), one=True) or abort(404)
    new = request.form["status"]
    if new == "cancelled":
        if bk["booked_by"] != g.user["id"] and not has_role("facilities"):
            abort(403)
    elif new in ("approved", "rejected"):
        if not has_role("facilities"):
            abort(403)
    else:
        abort(400)
    db = get_db()
    db.execute("UPDATE booking SET status = ? WHERE id = ?", (new, booking_id))
    notify(bk["booked_by"], f"Booking '{bk['title']}' was {new}", url_for("facilities.bookings"))
    audit(new, "booking", booking_id)
    db.commit()
    flash(f"Booking {new}.", "success")
    return redirect(request.referrer or url_for("facilities.bookings"))


# =========================================================================
# Maintenance
# =========================================================================
@bp.route("/maintenance", methods=["GET", "POST"])
@login_required
def maintenance():
    db = get_db()
    if request.method == "POST":
        f = request.form
        db.execute("INSERT INTO maintenance_request(room_id, reported_by, title, description, priority) VALUES (?,?,?,?,?)",
                   (f["room_id"], g.user["id"], f["title"].strip(), f.get("description"), f.get("priority", "medium")))
        for u in query("SELECT ur.user_id FROM user_role ur JOIN role r ON r.id = ur.role_id WHERE r.code = 'facilities'"):
            notify(u["user_id"], f"New maintenance issue: {f['title']}", url_for("facilities.maintenance"))
        db.commit()
        flash("Issue reported. Facilities has been notified.", "success")
        return redirect(url_for("facilities.maintenance"))
    sql = ("SELECT m.*, r.code AS room_code, u.full_name AS reporter, a.full_name AS assignee FROM maintenance_request m"
           " JOIN room r ON r.id = m.room_id JOIN app_user u ON u.id = m.reported_by"
           " LEFT JOIN app_user a ON a.id = m.assigned_to")
    rows = query(sql + " ORDER BY CASE m.status WHEN 'open' THEN 0 WHEN 'in_progress' THEN 1 ELSE 2 END,"
                 " CASE m.priority WHEN 'critical' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, m.id DESC")
    if not has_role("facilities"):
        rows = [r for r in rows if r["reported_by"] == g.user["id"]]
    techs = query("SELECT u.id, u.full_name FROM app_user u JOIN user_role ur ON ur.user_id = u.id JOIN role r ON r.id = ur.role_id"
                  " WHERE r.code IN ('facilities','admin')")
    return render_template("facilities/maintenance.html", rows=rows, techs=techs,
                           rooms=query("SELECT id, code, name FROM room ORDER BY code"),
                           room_id=request.args.get("room_id", type=int))


@bp.route("/maintenance/<int:req_id>", methods=["POST"])
@roles_required("facilities")
def maintenance_update(req_id):
    m = query("SELECT * FROM maintenance_request WHERE id = ?", (req_id,), one=True) or abort(404)
    status = request.form.get("status", m["status"])
    resolved_at = m["resolved_at"] if status in ("resolved", "closed") else None
    if status in ("resolved", "closed") and not resolved_at:
        resolved_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    db = get_db()
    db.execute("UPDATE maintenance_request SET status=?, assigned_to=?, resolved_at=? WHERE id=?",
               (status, request.form.get("assigned_to") or None, resolved_at, req_id))
    notify(m["reported_by"], f"Maintenance '{m['title']}' is now {status.replace('_', ' ')}", url_for("facilities.maintenance"))
    db.commit()
    return redirect(url_for("facilities.maintenance"))


# =========================================================================
# Administrative office: students & transcripts
# =========================================================================
@bp.route("/students")
@roles_required("registrar")
def students():
    q = request.args.get("q", "").strip()
    sql = ("SELECT s.*, u.full_name, u.email, p.code AS program FROM student s JOIN app_user u ON u.id = s.user_id"
           " JOIN program p ON p.id = s.program_id")
    params = []
    if q:
        sql += " WHERE u.full_name LIKE ? OR s.student_number LIKE ? OR u.email LIKE ?"
        params = [f"%{q}%"] * 3
    rows = query(sql + " ORDER BY s.student_number", params)
    attrs, extra = eav.bulk_display("student", [r["id"] for r in rows])
    return render_template("facilities/students.html", rows=rows, attrs=attrs, extra=extra, q=q)


@bp.route("/students/new", methods=["GET", "POST"])
@bp.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
@roles_required("registrar")
def student_form(student_id=None):
    st = query("SELECT s.*, u.full_name, u.email, u.username, u.phone FROM student s JOIN app_user u ON u.id = s.user_id"
               " WHERE s.id = ?", (student_id,), one=True) if student_id else None
    errors = {}
    if request.method == "POST":
        f = request.form
        clean, errors = eav.validate("student", f, student_id)
        if not errors:
            db = get_db()
            if st:
                db.execute("UPDATE app_user SET full_name=?, email=?, phone=? WHERE id=?",
                           (f["full_name"].strip(), f["email"].strip(), f.get("phone"), st["user_id"]))
                db.execute("UPDATE student SET program_id=?, enrollment_year=?, date_of_birth=?, status=? WHERE id=?",
                           (f["program_id"], int(f["enrollment_year"]), f.get("date_of_birth") or None, f["status"], student_id))
            else:
                student_id = create_student(f["full_name"].strip(), f["email"].strip(), f["program_id"],
                                            int(f["enrollment_year"]), f.get("date_of_birth") or None, f.get("phone"))
            eav.save_values("student", student_id, clean)
            audit("save", "student", student_id)
            db.commit()
            flash("Student record saved.", "success")
            return redirect(url_for("facilities.student_detail", student_id=student_id))
    return render_template("facilities/student_form.html", st=st, errors=errors, attrs=eav.attributes("student"),
                           values=eav.get_values("student", student_id) if student_id else {},
                           programs=query("SELECT * FROM program WHERE is_active=1 ORDER BY name"))


def create_student(full_name, email, program_id, year, dob=None, phone=None):
    """Create login + student record; returns student id (used by admissions too)."""
    db = get_db()
    base = email.split("@")[0].lower().replace(" ", ".")[:20] or "student"
    username = base if len(base) >= 3 else base + "001"
    n = 1
    while query("SELECT 1 FROM app_user WHERE username = ?", (username,), one=True):
        n += 1
        username = f"{base}{n}"
    user_id = db.execute("INSERT INTO app_user(username, password_hash, full_name, email, phone) VALUES (?,?,?,?,?)",
                         (username, hash_password("changeme"), full_name, email, phone)).lastrowid
    db.execute("INSERT INTO user_role(user_id, role_id) SELECT ?, id FROM role WHERE code = 'student'", (user_id,))
    seq = (query("SELECT COUNT(*) c FROM student WHERE enrollment_year = ?", (year,), one=True)["c"] or 0) + 1
    number = f"{year}{seq:04d}"
    while query("SELECT 1 FROM student WHERE student_number = ?", (number,), one=True):
        seq += 1
        number = f"{year}{seq:04d}"
    return db.execute("INSERT INTO student(user_id, student_number, program_id, enrollment_year, date_of_birth)"
                      " VALUES (?,?,?,?,?)", (user_id, number, program_id, year, dob)).lastrowid


@bp.route("/students/<int:student_id>")
@login_required
def student_detail(student_id):
    if not can_view_student(student_id):
        abort(403)
    st = query("SELECT s.*, u.full_name, u.email, u.phone, u.username, p.name AS program FROM student s"
               " JOIN app_user u ON u.id = s.user_id JOIN program p ON p.id = s.program_id WHERE s.id = ?",
               (student_id,), one=True) or abort(404)
    lines, gpa, earned = transcript(student_id)
    guardians = query("SELECT u.full_name, u.email, gl.relationship, gl.is_verified FROM guardian_link gl"
                      " JOIN app_user u ON u.id = gl.parent_user_id WHERE gl.student_id = ?", (student_id,))
    return render_template("facilities/student_detail.html", st=st, lines=lines, gpa=gpa, earned=earned,
                           guardians=guardians, extra=eav.get_display("student", student_id),
                           requests=query("SELECT * FROM transcript_request WHERE student_id = ? ORDER BY id DESC", (student_id,)))


@bp.route("/students/<int:student_id>/transcript")
@login_required
def transcript_view(student_id):
    if not can_view_student(student_id):
        abort(403)
    st = query("SELECT s.*, u.full_name, p.name AS program, p.total_credits_required FROM student s"
               " JOIN app_user u ON u.id = s.user_id JOIN program p ON p.id = s.program_id WHERE s.id = ?",
               (student_id,), one=True) or abort(404)
    lines, gpa, earned = transcript(student_id)
    return render_template("facilities/transcript.html", st=st, lines=lines, gpa=gpa, earned=earned,
                           generated=datetime.now().strftime("%Y-%m-%d %H:%M"))


@bp.route("/transcript-requests", methods=["GET", "POST"])
@login_required
def transcript_requests():
    db = get_db()
    if request.method == "POST":
        if not g.get("student"):
            abort(403)
        db.execute("INSERT INTO transcript_request(student_id, requested_by, purpose) VALUES (?,?,?)",
                   (g.student["id"], g.user["id"], request.form.get("purpose")))
        for u in query("SELECT ur.user_id FROM user_role ur JOIN role r ON r.id = ur.role_id WHERE r.code = 'registrar'"):
            notify(u["user_id"], f"Transcript requested by {g.user['full_name']}", url_for("facilities.transcript_requests"))
        db.commit()
        flash("Transcript request submitted.", "success")
        return redirect(url_for("facilities.transcript_requests"))
    sql = ("SELECT tr.*, u.full_name, s.student_number FROM transcript_request tr JOIN student s ON s.id = tr.student_id"
           " JOIN app_user u ON u.id = s.user_id")
    if has_role("registrar"):
        rows = query(sql + " ORDER BY tr.status = 'requested' DESC, tr.id DESC")
    elif g.get("student"):
        rows = query(sql + " WHERE tr.student_id = ? ORDER BY tr.id DESC", (g.student["id"],))
    else:
        abort(403)
    return render_template("facilities/transcript_requests.html", rows=rows)


@bp.route("/transcript-requests/<int:req_id>", methods=["POST"])
@roles_required("registrar")
def transcript_request_update(req_id):
    tr = query("SELECT tr.*, s.user_id FROM transcript_request tr JOIN student s ON s.id = tr.student_id WHERE tr.id = ?",
               (req_id,), one=True) or abort(404)
    status = request.form["status"]
    db = get_db()
    db.execute("UPDATE transcript_request SET status = ?, issued_at = CASE WHEN ? = 'issued' THEN datetime('now') END"
               " WHERE id = ?", (status, status, req_id))
    notify(tr["user_id"], f"Your transcript request was {status}",
           url_for("facilities.transcript_view", student_id=tr["student_id"]))
    db.commit()
    return redirect(url_for("facilities.transcript_requests"))


# =========================================================================
# Admissions (public application form -> registrar review -> student record)
# =========================================================================
@bp.route("/admissions/apply", methods=["GET", "POST"])
def admission_apply():
    errors = {}
    if request.method == "POST":
        f = request.form
        clean, errors = eav.validate("admission", f)
        if not errors:
            db = get_db()
            app_id = db.execute("INSERT INTO admission_application(applicant_name, email, phone, program_id, previous_gpa,"
                                " statement) VALUES (?,?,?,?,?,?)",
                                (f["applicant_name"].strip(), f["email"].strip(), f.get("phone"), f["program_id"],
                                 float(f["previous_gpa"]) if f.get("previous_gpa") else None, f.get("statement"))).lastrowid
            eav.save_values("admission", app_id, clean)
            db.commit()
            return render_template("facilities/apply_done.html", app_id=app_id)
    return render_template("facilities/apply.html", errors=errors, attrs=eav.attributes("admission"), values={},
                           programs=query("SELECT * FROM program WHERE is_active=1 ORDER BY name"))


@bp.route("/admissions")
@roles_required("registrar")
def admissions():
    status = request.args.get("status")
    sql = ("SELECT a.*, p.code AS program FROM admission_application a JOIN program p ON p.id = a.program_id")
    rows = query(sql + (" WHERE a.status = ?" if status else "") + " ORDER BY a.submitted_at DESC",
                 (status,) if status else ())
    attrs, extra = eav.bulk_display("admission", [r["id"] for r in rows])
    return render_template("facilities/admissions.html", rows=rows, status=status)


@bp.route("/admissions/<int:app_id>", methods=["GET", "POST"])
@roles_required("registrar")
def admission_detail(app_id):
    a = query("SELECT a.*, p.name AS program FROM admission_application a JOIN program p ON p.id = a.program_id"
              " WHERE a.id = ?", (app_id,), one=True) or abort(404)
    errors = {}
    if request.method == "POST":
        f = request.form
        db = get_db()
        if f.get("action") == "attributes":
            clean, errors = eav.validate("admission", f, app_id)
            if not errors:
                eav.save_values("admission", app_id, clean)
                db.commit()
                flash("Application data updated.", "success")
                return redirect(url_for("facilities.admission_detail", app_id=app_id))
        else:
            decision = f["status"]
            student_id = a["student_id"]
            if decision == "accepted" and not student_id:
                student_id = create_student(a["applicant_name"], a["email"], a["program_id"], datetime.now().year, phone=a["phone"])
            db.execute("UPDATE admission_application SET status=?, decision_notes=?, reviewed_by=?, student_id=? WHERE id=?",
                       (decision, f.get("decision_notes"), g.user["id"], student_id if decision == "accepted" else None, app_id))
            audit(decision, "admission_application", app_id)
            db.commit()
            flash(f"Application marked as {decision.replace('_', ' ')}."
                  + (" Student record and login created (password: changeme)." if decision == "accepted" and not a["student_id"] else ""),
                  "success")
            return redirect(url_for("facilities.admission_detail", app_id=app_id))
    return render_template("facilities/admission_detail.html", a=a, errors=errors, attrs=eav.attributes("admission"),
                           values=eav.get_values("admission", app_id), extra=eav.get_display("admission", app_id))


# =========================================================================
# Resource allocation
# =========================================================================
RES_SQL = ("SELECT r.*, l.label AS rtype, d.code AS dept,"
           " COALESCE((SELECT SUM(quantity) FROM resource_allocation a WHERE a.resource_id = r.id AND a.returned_at IS NULL), 0) AS allocated"
           " FROM resource r JOIN lookup l ON l.id = r.resource_type_id LEFT JOIN department d ON d.id = r.owner_department_id")


@bp.route("/resources")
@login_required
def resources():
    type_id = request.args.get("type")
    rows = query(RES_SQL + (" WHERE r.resource_type_id = ?" if type_id else "") + " ORDER BY r.code",
                 (type_id,) if type_id else ())
    attrs, extra = eav.bulk_display("resource", [r["id"] for r in rows])
    mine = query("SELECT a.*, r.name, r.code FROM resource_allocation a JOIN resource r ON r.id = a.resource_id"
                 " WHERE a.user_id = ? AND a.returned_at IS NULL", (g.user["id"],))
    return render_template("facilities/resources.html", rows=rows, attrs=attrs, extra=extra, mine=mine,
                           types=lookup_options("resource_type"))


@bp.route("/resources/new", methods=["GET", "POST"])
@bp.route("/resources/<int:res_id>/edit", methods=["GET", "POST"])
@roles_required("facilities")
def resource_form(res_id=None):
    res = query("SELECT * FROM resource WHERE id = ?", (res_id,), one=True) if res_id else None
    errors = {}
    if request.method == "POST":
        f = request.form
        clean, errors = eav.validate("resource", f, res_id)
        if not errors:
            db = get_db()
            vals = (f["code"].strip(), f["name"].strip(), f["resource_type_id"], int(f["total_quantity"]),
                    f.get("owner_department_id") or None, 1 if f.get("is_active") else 0)
            if res:
                db.execute("UPDATE resource SET code=?, name=?, resource_type_id=?, total_quantity=?, owner_department_id=?,"
                           " is_active=? WHERE id=?", (*vals, res_id))
            else:
                res_id = db.execute("INSERT INTO resource(code, name, resource_type_id, total_quantity, owner_department_id,"
                                    " is_active) VALUES (?,?,?,?,?,?)", vals).lastrowid
            eav.save_values("resource", res_id, clean)
            audit("save", "resource", res_id)
            db.commit()
            flash("Resource saved.", "success")
            return redirect(url_for("facilities.resource_detail", res_id=res_id))
    return render_template("facilities/resource_form.html", res=res, errors=errors, attrs=eav.attributes("resource"),
                           values=eav.get_values("resource", res_id) if res_id else {}, types=lookup_options("resource_type"),
                           departments=query("SELECT * FROM department WHERE is_active=1 ORDER BY name"))


@bp.route("/resources/<int:res_id>", methods=["GET", "POST"])
@login_required
def resource_detail(res_id):
    res = query(RES_SQL + " WHERE r.id = ?", (res_id,), one=True) or abort(404)
    if request.method == "POST":
        if not has_role("facilities"):
            abort(403)
        f = request.form
        target = f["target_type"]
        db = get_db()
        db.execute("INSERT INTO resource_allocation(resource_id, target_type, department_id, user_id, quantity, allocated_by,"
                   " due_back, notes) VALUES (?,?,?,?,?,?,?,?)",
                   (res_id, target, f.get("department_id") if target == "department" else None,
                    f.get("user_id") if target != "department" else None, int(f["quantity"]), g.user["id"],
                    f.get("due_back") or None, f.get("notes")))
        if target != "department":
            notify(int(f["user_id"]), f"{f['quantity']} x {res['name']} allocated to you", url_for("facilities.resources"))
        audit("allocate", "resource", res_id, f"{target} x{f['quantity']}")
        db.commit()
        flash("Resource allocated.", "success")
        return redirect(url_for("facilities.resource_detail", res_id=res_id))
    allocations = query(
        "SELECT a.*, d.name AS dept, u.full_name AS holder, b.full_name AS by_name FROM resource_allocation a"
        " LEFT JOIN department d ON d.id = a.department_id LEFT JOIN app_user u ON u.id = a.user_id"
        " JOIN app_user b ON b.id = a.allocated_by WHERE a.resource_id = ? ORDER BY a.returned_at IS NOT NULL, a.id DESC", (res_id,))
    return render_template(
        "facilities/resource_detail.html", res=res, allocations=allocations, extra=eav.get_display("resource", res_id),
        departments=query("SELECT * FROM department WHERE is_active=1 ORDER BY name"),
        staff_users=query("SELECT u.id, u.full_name FROM staff s JOIN app_user u ON u.id = s.user_id ORDER BY u.full_name"),
        student_users=query("SELECT u.id, u.full_name FROM student s JOIN app_user u ON u.id = s.user_id ORDER BY u.full_name"))


@bp.route("/allocations/<int:alloc_id>/return", methods=["POST"])
@roles_required("facilities")
def allocation_return(alloc_id):
    a = query("SELECT * FROM resource_allocation WHERE id = ?", (alloc_id,), one=True) or abort(404)
    db = get_db()
    db.execute("UPDATE resource_allocation SET returned_at = datetime('now') WHERE id = ?", (alloc_id,))
    audit("return", "resource_allocation", alloc_id)
    db.commit()
    return redirect(url_for("facilities.resource_detail", res_id=a["resource_id"]))
