"""Community module (Sprint 4).

* Parent-to-teacher communication: parent portal (children, progress,
  teachers), secure conversations restricted to participants.
* Student-to-staff communication: direct messages, meeting requests based
  on office hours, Q&A / academic guidance forum.
* Announcements & events: targeted announcements (role / department /
  section, priority, pinning, expiry), events & deadlines with RSVP.
"""
from datetime import datetime

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .. import eav
from ..auth import has_role, login_required, roles_required
from ..db import audit, get_db, lookup_options, notify, query
from ..services import letter_for, section_progress

bp = Blueprint("community", __name__, url_prefix="/community")


def _dt(value):
    return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M") if value else None


# =========================================================================
# Announcements
# =========================================================================
def visible_announcements(limit=None, include_all=False):
    """Announcements targeted at the current user (role, department, enrolled/taught section)."""
    if g.get("user") is None:
        return []
    roles = list(g.roles) or ["-"]
    dept_ids = [d for d in (g.staff["department_id"] if g.get("staff") else None,
                            query("SELECT department_id FROM program WHERE id = ?", (g.student["program_id"],), one=True)["department_id"]
                            if g.get("student") else None) if d]
    section_ids = [r["id"] for r in query(
        "SELECT s.id FROM course_section s LEFT JOIN enrollment e ON e.section_id = s.id AND e.student_id = ?"
        " LEFT JOIN section_ta t ON t.section_id = s.id WHERE e.id IS NOT NULL OR s.instructor_id = ? OR t.staff_id = ?",
        (g.student["id"] if g.get("student") else -1, g.staff["id"] if g.get("staff") else -1, g.staff["id"] if g.get("staff") else -1))]
    if "parent" in g.roles:  # parents see announcements of their children's sections
        section_ids += [r["section_id"] for r in query(
            "SELECT e.section_id FROM guardian_link gl JOIN enrollment e ON e.student_id = gl.student_id"
            " WHERE gl.parent_user_id = ? AND gl.is_verified = 1", (g.user["id"],))]
    rm = ",".join("?" * len(roles))
    dm = ",".join("?" * len(dept_ids)) or "NULL"
    sm = ",".join("?" * len(section_ids)) or "NULL"
    sql = ("SELECT a.*, u.full_name AS author, d.code AS dept, c.code AS course FROM announcement a"
           " JOIN app_user u ON u.id = a.author_id LEFT JOIN department d ON d.id = a.department_id"
           " LEFT JOIN course_section s ON s.id = a.section_id LEFT JOIN course c ON c.id = s.course_id WHERE 1=1")
    params = []
    if not (include_all and has_role()):
        sql += (f" AND a.publish_at <= datetime('now', 'localtime') AND (a.expires_at IS NULL OR a.expires_at > datetime('now', 'localtime'))"
                f" AND (a.audience_role IS NULL OR a.audience_role IN ({rm}))"
                f" AND (a.department_id IS NULL OR a.department_id IN ({dm}))"
                f" AND (a.section_id IS NULL OR a.section_id IN ({sm}) OR a.author_id = ?)")
        params = roles + dept_ids + section_ids + [g.user["id"]]
    sql += " ORDER BY a.is_pinned DESC, CASE a.priority WHEN 'urgent' THEN 0 WHEN 'important' THEN 1 ELSE 2 END, a.publish_at DESC"
    if limit:
        sql += f" LIMIT {int(limit)}"
    return query(sql, params)


@bp.route("/announcements", methods=["GET", "POST"])
@login_required
def announcements():
    can_post = has_role("registrar", "professor", "hr", "facilities")
    if request.method == "POST":
        if not can_post:
            abort(403)
        f = request.form
        section_id = f.get("section_id") or None
        if section_id and not has_role("registrar") and not query(
                "SELECT 1 FROM course_section WHERE id = ? AND instructor_id = ?", (section_id, g.staff["id"] if g.get("staff") else -1), one=True):
            abort(403)
        db = get_db()
        db.execute("INSERT INTO announcement(title, body, author_id, audience_role, department_id, section_id, priority, is_pinned,"
                   " publish_at, expires_at) VALUES (?,?,?,?,?,?,?,?,COALESCE(?, datetime('now','localtime')),?)",
                   (f["title"].strip(), f["body"].strip(), g.user["id"], f.get("audience_role") or None, f.get("department_id") or None,
                    section_id, f.get("priority", "normal"), 1 if f.get("is_pinned") else 0, _dt(f.get("publish_at")), _dt(f.get("expires_at"))))
        if f.get("priority") == "urgent":
            targets = query("SELECT DISTINCT u.id FROM app_user u JOIN user_role ur ON ur.user_id = u.id JOIN role r ON r.id = ur.role_id"
                            " WHERE u.is_active = 1" + (" AND r.code = ?" if f.get("audience_role") else ""),
                            (f["audience_role"],) if f.get("audience_role") else ())
            for t in targets:
                notify(t["id"], f"URGENT: {f['title']}", url_for("community.announcements"))
        audit("create", "announcement")
        db.commit()
        flash("Announcement posted.", "success")
        return redirect(url_for("community.announcements"))
    my_sections = query("SELECT s.id, c.code, s.section_code FROM course_section s JOIN course c ON c.id = s.course_id"
                        + ("" if has_role("registrar") else " WHERE s.instructor_id = ?"),
                        () if has_role("registrar") else (g.staff["id"] if g.get("staff") else -1,))
    return render_template("community/announcements.html", rows=visible_announcements(include_all=True), can_post=can_post,
                           roles=query("SELECT code, name FROM role ORDER BY name"), sections=my_sections,
                           departments=query("SELECT * FROM department ORDER BY name"))


@bp.route("/announcements/<int:ann_id>/delete", methods=["POST"])
@login_required
def announcement_delete(ann_id):
    a = query("SELECT * FROM announcement WHERE id = ?", (ann_id,), one=True) or abort(404)
    if a["author_id"] != g.user["id"] and not has_role():
        abort(403)
    db = get_db()
    db.execute("DELETE FROM announcement WHERE id = ?", (ann_id,))
    db.commit()
    return redirect(url_for("community.announcements"))


# =========================================================================
# Events & deadlines
# =========================================================================
@bp.route("/events", methods=["GET", "POST"])
@login_required
def events():
    can_post = has_role("registrar", "professor", "facilities", "hr")
    errors = {}
    if request.method == "POST":
        if not can_post:
            abort(403)
        f = request.form
        clean, errors = eav.validate("event", f)
        if not errors:
            db = get_db()
            eid = db.execute("INSERT INTO event(title, description, category_id, location, room_id, start_at, end_at, is_deadline,"
                             " capacity, organizer_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
                             (f["title"].strip(), f.get("description"), f["category_id"], f.get("location"), f.get("room_id") or None,
                              _dt(f["start_at"]), _dt(f.get("end_at")), 1 if f.get("is_deadline") else 0,
                              f.get("capacity") or None, g.user["id"])).lastrowid
            eav.save_values("event", eid, clean)
            db.commit()
            flash("Event published.", "success")
            return redirect(url_for("community.events"))
    show = request.args.get("show", "upcoming")
    where = " WHERE COALESCE(e.end_at, e.start_at) >= datetime('now', 'localtime')" if show == "upcoming" else ""
    rows = query("SELECT e.*, l.label AS category, u.full_name AS organizer, r.code AS room_code,"
                 " (SELECT COUNT(*) FROM event_rsvp x WHERE x.event_id = e.id AND x.status = 'going') AS going,"
                 " (SELECT status FROM event_rsvp x WHERE x.event_id = e.id AND x.user_id = ?) AS my_rsvp"
                 " FROM event e JOIN lookup l ON l.id = e.category_id JOIN app_user u ON u.id = e.organizer_id"
                 " LEFT JOIN room r ON r.id = e.room_id" + where + " ORDER BY e.start_at", (g.user["id"],))
    attrs, extra = eav.bulk_display("event", [r["id"] for r in rows])
    all_extra = {r["id"]: eav.get_display("event", r["id"]) for r in rows}
    return render_template("community/events.html", rows=rows, can_post=can_post, show=show, errors=errors, all_extra=all_extra,
                           categories=lookup_options("event_category"), attrs=eav.attributes("event"), values={},
                           rooms=query("SELECT id, code, name FROM room WHERE is_active = 1 ORDER BY code"))


@bp.route("/events/<int:event_id>/rsvp", methods=["POST"])
@login_required
def rsvp(event_id):
    db = get_db()
    status = request.form["status"]
    db.execute("DELETE FROM event_rsvp WHERE event_id = ? AND user_id = ?", (event_id, g.user["id"]))
    db.execute("INSERT INTO event_rsvp(event_id, user_id, status) VALUES (?,?,?)", (event_id, g.user["id"], status))
    db.commit()
    return redirect(url_for("community.events"))


# =========================================================================
# Secure messaging (parent<->teacher, student<->staff)
# =========================================================================
def _contacts():
    """Users the current user is allowed to start a conversation with."""
    uid = g.user["id"]
    if "parent" in g.roles and not has_role():
        # teachers (instructors + TAs) of the parent's verified children
        return query(
            "SELECT DISTINCT u.id, u.full_name, 'Teacher of ' || cu.full_name AS context, gl.student_id"
            " FROM guardian_link gl JOIN enrollment e ON e.student_id = gl.student_id AND e.status <> 'dropped'"
            " JOIN course_section s ON s.id = e.section_id LEFT JOIN section_ta t ON t.section_id = s.id"
            " JOIN staff st ON st.id = s.instructor_id OR st.id = t.staff_id JOIN app_user u ON u.id = st.user_id"
            " JOIN student cs ON cs.id = gl.student_id JOIN app_user cu ON cu.id = cs.user_id"
            " WHERE gl.parent_user_id = ? AND gl.is_verified = 1 ORDER BY u.full_name", (uid,))
    if g.get("student") and not g.get("staff"):
        return query("SELECT u.id, u.full_name, COALESCE(s.title, l.label) AS context, NULL AS student_id FROM staff s"
                     " JOIN app_user u ON u.id = s.user_id JOIN lookup l ON l.id = s.staff_type_id WHERE s.is_active = 1"
                     " AND u.id <> ? ORDER BY u.full_name", (uid,))
    # staff & admins: everybody
    return query("SELECT u.id, u.full_name, GROUP_CONCAT(r.name, ', ') AS context, NULL AS student_id FROM app_user u"
                 " JOIN user_role ur ON ur.user_id = u.id JOIN role r ON r.id = ur.role_id WHERE u.is_active = 1 AND u.id <> ?"
                 " GROUP BY u.id ORDER BY u.full_name", (uid,))


@bp.route("/messages", methods=["GET", "POST"])
@login_required
def messages():
    uid = g.user["id"]
    if request.method == "POST":
        f = request.form
        to = int(f["to_user"])
        allowed = {c["id"]: c for c in _contacts()}
        if to not in allowed:
            abort(403)
        kind, student_id = "general", None
        if "parent" in g.roles and not has_role():
            kind = "parent_teacher"
            student_id = int(f.get("student_id") or allowed[to]["student_id"])
        elif g.get("student") or query("SELECT 1 FROM student WHERE user_id = ?", (to,), one=True):
            kind = "student_staff"
        db = get_db()
        conv = db.execute("INSERT INTO conversation(subject, kind, student_id, created_by) VALUES (?,?,?,?)",
                          (f["subject"].strip(), kind, student_id, uid)).lastrowid
        for p in {uid, to}:
            db.execute("INSERT INTO conversation_participant(conversation_id, user_id) VALUES (?,?)", (conv, p))
        db.execute("INSERT INTO message(conversation_id, sender_id, body) VALUES (?,?,?)", (conv, uid, f["body"]))
        notify(to, f"New message from {g.user['full_name']}: {f['subject']}", url_for("community.conversation", conv_id=conv))
        db.commit()
        return redirect(url_for("community.conversation", conv_id=conv))
    convs = query(
        "SELECT c.*, (SELECT GROUP_CONCAT(u.full_name, ', ') FROM conversation_participant p2 JOIN app_user u ON u.id = p2.user_id"
        "   WHERE p2.conversation_id = c.id AND p2.user_id <> ?) AS others,"
        " (SELECT MAX(sent_at) FROM message m WHERE m.conversation_id = c.id) AS last_at,"
        " (SELECT COUNT(*) FROM message m WHERE m.conversation_id = c.id AND m.sender_id <> ?"
        "   AND (p.last_read_at IS NULL OR m.sent_at > p.last_read_at)) AS unread"
        " FROM conversation c JOIN conversation_participant p ON p.conversation_id = c.id AND p.user_id = ?"
        " ORDER BY last_at DESC", (uid, uid, uid))
    children = query("SELECT s.id, u.full_name FROM guardian_link gl JOIN student s ON s.id = gl.student_id"
                     " JOIN app_user u ON u.id = s.user_id WHERE gl.parent_user_id = ? AND gl.is_verified = 1", (uid,))
    return render_template("community/messages.html", convs=convs, contacts=_contacts(), children=children,
                           to=request.args.get("to", type=int))


@bp.route("/messages/<int:conv_id>", methods=["GET", "POST"])
@login_required
def conversation(conv_id):
    uid = g.user["id"]
    if not query("SELECT 1 FROM conversation_participant WHERE conversation_id = ? AND user_id = ?", (conv_id, uid), one=True):
        abort(403)  # secure: only participants can read
    db = get_db()
    conv = query("SELECT c.*, u.full_name AS child FROM conversation c LEFT JOIN student s ON s.id = c.student_id"
                 " LEFT JOIN app_user u ON u.id = s.user_id WHERE c.id = ?", (conv_id,), one=True)
    if request.method == "POST":
        db.execute("INSERT INTO message(conversation_id, sender_id, body) VALUES (?,?,?)", (conv_id, uid, request.form["body"]))
        for p in query("SELECT user_id FROM conversation_participant WHERE conversation_id = ? AND user_id <> ?", (conv_id, uid)):
            notify(p["user_id"], f"New reply from {g.user['full_name']}: {conv['subject']}", url_for("community.conversation", conv_id=conv_id))
        db.commit()
        return redirect(url_for("community.conversation", conv_id=conv_id))
    db.execute("UPDATE conversation_participant SET last_read_at = datetime('now') WHERE conversation_id = ? AND user_id = ?", (conv_id, uid))
    db.commit()
    return render_template("community/conversation.html", conv=conv,
                           msgs=query("SELECT m.*, u.full_name FROM message m JOIN app_user u ON u.id = m.sender_id"
                                      " WHERE m.conversation_id = ? ORDER BY m.sent_at, m.id", (conv_id,)),
                           participants=query("SELECT u.full_name FROM conversation_participant p JOIN app_user u ON u.id = p.user_id"
                                              " WHERE p.conversation_id = ?", (conv_id,)))


# =========================================================================
# Parent portal
# =========================================================================
@bp.route("/parent")
@roles_required("parent")
def parent_portal():
    children = []
    for c in query("SELECT s.*, u.full_name, p.name AS program, gl.relationship FROM guardian_link gl"
                   " JOIN student s ON s.id = gl.student_id JOIN app_user u ON u.id = s.user_id JOIN program p ON p.id = s.program_id"
                   " WHERE gl.parent_user_id = ? AND gl.is_verified = 1", (g.user["id"],)):
        courses = []
        for e in query("SELECT e.*, c.code, c.title, s.id AS section_id, u.full_name AS teacher, u.id AS teacher_user"
                       " FROM enrollment e JOIN course_section s ON s.id = e.section_id JOIN course c ON c.id = s.course_id"
                       " LEFT JOIN staff st ON st.id = s.instructor_id LEFT JOIN app_user u ON u.id = st.user_id"
                       " WHERE e.student_id = ? AND e.status <> 'dropped'", (c["id"],)):
            pct, weight, _ = section_progress(c["id"], e["section_id"])
            courses.append({"e": e, "pct": pct, "weight": weight, "letter": letter_for(pct)})
        children.append({"c": c, "courses": courses})
    pending = query("SELECT gl.*, u.full_name FROM guardian_link gl JOIN student s ON s.id = gl.student_id"
                    " JOIN app_user u ON u.id = s.user_id WHERE gl.parent_user_id = ? AND gl.is_verified = 0", (g.user["id"],))
    return render_template("community/parent.html", children=children, pending=pending,
                           announcements=visible_announcements(limit=5))


@bp.route("/guardians", methods=["GET", "POST"])
@roles_required("registrar")
def guardians():
    """Registrar links parents to students and verifies the relationship."""
    db = get_db()
    if request.method == "POST":
        f = request.form
        if f.get("verify"):
            p, s = f["verify"].split(":")
            db.execute("UPDATE guardian_link SET is_verified = 1 WHERE parent_user_id = ? AND student_id = ?", (int(p), int(s)))
            notify(int(p), "Your guardian link has been verified - you can now follow your child's progress", url_for("community.parent_portal"))
        else:
            db.execute("INSERT INTO guardian_link(parent_user_id, student_id, relationship, is_verified) VALUES (?,?,?,1)",
                       (int(f["parent_user_id"]), int(f["student_id"]), f.get("relationship", "parent")))
        db.commit()
        return redirect(url_for("community.guardians"))
    return render_template(
        "community/guardians.html",
        links=query("SELECT gl.*, pu.full_name AS parent, su.full_name AS student, s.student_number FROM guardian_link gl"
                    " JOIN app_user pu ON pu.id = gl.parent_user_id JOIN student s ON s.id = gl.student_id"
                    " JOIN app_user su ON su.id = s.user_id ORDER BY gl.is_verified, pu.full_name"),
        parents=query("SELECT u.id, u.full_name FROM app_user u JOIN user_role ur ON ur.user_id = u.id JOIN role r ON r.id = ur.role_id"
                      " WHERE r.code = 'parent' ORDER BY u.full_name"),
        students=query("SELECT s.id, u.full_name, s.student_number FROM student s JOIN app_user u ON u.id = s.user_id ORDER BY u.full_name"))


# =========================================================================
# Meetings with professors
# =========================================================================
@bp.route("/meetings", methods=["GET", "POST"])
@login_required
def meetings():
    uid = g.user["id"]
    db = get_db()
    if request.method == "POST":
        f = request.form
        if f.get("meeting_id"):
            m = query("SELECT * FROM meeting_request WHERE id = ?", (int(f["meeting_id"]),), one=True) or abort(404)
            status = f["status"]
            if status in ("confirmed", "declined", "completed") and m["staff_user_id"] != uid:
                abort(403)
            if status == "cancelled" and uid not in (m["staff_user_id"], m["student_user_id"]):
                abort(403)
            db.execute("UPDATE meeting_request SET status = ?, response_note = COALESCE(?, response_note) WHERE id = ?",
                       (status, f.get("response_note") or None, m["id"]))
            other = m["student_user_id"] if uid == m["staff_user_id"] else m["staff_user_id"]
            notify(other, f"Meeting '{m['topic']}' {status}", url_for("community.meetings"))
        else:
            if not g.get("student"):
                abort(403)
            db.execute("INSERT INTO meeting_request(student_user_id, staff_user_id, topic, requested_start, duration_minutes, mode)"
                       " VALUES (?,?,?,?,?,?)", (uid, int(f["staff_user_id"]), f["topic"].strip(), _dt(f["requested_start"]),
                                                 int(f.get("duration_minutes") or 30), f.get("mode", "in_person")))
            notify(int(f["staff_user_id"]), f"Meeting request from {g.user['full_name']}: {f['topic']}", url_for("community.meetings"))
            flash("Meeting request sent.", "success")
        db.commit()
        return redirect(url_for("community.meetings"))
    rows = query("SELECT m.*, su.full_name AS student_name, tu.full_name AS staff_name FROM meeting_request m"
                 " JOIN app_user su ON su.id = m.student_user_id JOIN app_user tu ON tu.id = m.staff_user_id"
                 " WHERE m.student_user_id = ? OR m.staff_user_id = ? ORDER BY m.requested_start DESC", (uid, uid))
    staff = query("SELECT u.id, u.full_name, s.id AS staff_id FROM staff s JOIN app_user u ON u.id = s.user_id"
                  " JOIN lookup l ON l.id = s.staff_type_id WHERE l.code <> 'admin_staff' AND s.is_active = 1 ORDER BY u.full_name")
    hours = {s["id"]: query("SELECT * FROM office_hour WHERE staff_id = ? ORDER BY day_of_week", (s["staff_id"],)) for s in staff}
    return render_template("community/meetings.html", rows=rows, staff=staff, hours=hours,
                           days=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], to=request.args.get("to", type=int))


# =========================================================================
# Forum (Q&A / academic guidance)
# =========================================================================
@bp.route("/forum", methods=["GET", "POST"])
@login_required
def forum():
    db = get_db()
    if request.method == "POST":
        f = request.form
        tid = db.execute("INSERT INTO forum_thread(course_id, title, author_id) VALUES (?,?,?)",
                         (f.get("course_id") or None, f["title"].strip(), g.user["id"])).lastrowid
        db.execute("INSERT INTO forum_post(thread_id, author_id, body) VALUES (?,?,?)", (tid, g.user["id"], f["body"]))
        db.commit()
        return redirect(url_for("community.thread", thread_id=tid))
    course_id = request.args.get("course", type=int)
    rows = query("SELECT t.*, u.full_name, c.code AS course, (SELECT COUNT(*) - 1 FROM forum_post p WHERE p.thread_id = t.id) AS replies,"
                 " (SELECT MAX(created_at) FROM forum_post p WHERE p.thread_id = t.id) AS last_at FROM forum_thread t"
                 " JOIN app_user u ON u.id = t.author_id LEFT JOIN course c ON c.id = t.course_id"
                 + (" WHERE t.course_id = ?" if course_id else "") + " ORDER BY last_at DESC", (course_id,) if course_id else ())
    return render_template("community/forum.html", rows=rows, course_id=course_id,
                           courses=query("SELECT id, code, title FROM course WHERE is_active = 1 ORDER BY code"))


@bp.route("/forum/<int:thread_id>", methods=["GET", "POST"])
@login_required
def thread(thread_id):
    t = query("SELECT t.*, u.full_name, c.code AS course FROM forum_thread t JOIN app_user u ON u.id = t.author_id"
              " LEFT JOIN course c ON c.id = t.course_id WHERE t.id = ?", (thread_id,), one=True) or abort(404)
    db = get_db()
    if request.method == "POST":
        f = request.form
        if f.get("answer"):
            if not (g.get("staff") or t["author_id"] == g.user["id"]):
                abort(403)
            db.execute("UPDATE forum_post SET is_answer = 1 WHERE id = ? AND thread_id = ?", (int(f["answer"]), thread_id))
        else:
            db.execute("INSERT INTO forum_post(thread_id, author_id, body) VALUES (?,?,?)", (thread_id, g.user["id"], f["body"]))
            if t["author_id"] != g.user["id"]:
                notify(t["author_id"], f"New reply to '{t['title']}'", url_for("community.thread", thread_id=thread_id))
        db.commit()
        return redirect(url_for("community.thread", thread_id=thread_id))
    posts = query("SELECT p.*, u.full_name, (SELECT 1 FROM staff s WHERE s.user_id = p.author_id) AS is_staff FROM forum_post p"
                  " JOIN app_user u ON u.id = p.author_id WHERE p.thread_id = ? ORDER BY p.id", (thread_id,))
    return render_template("community/thread.html", t=t, posts=posts, can_mark=bool(g.get("staff")) or t["author_id"] == g.user["id"])
