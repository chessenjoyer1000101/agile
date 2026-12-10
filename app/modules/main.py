"""Dashboard, notifications and profile."""
from flask import Blueprint, g, redirect, render_template, request, url_for

from ..auth import login_required
from ..db import execute, get_db, query
from ..modules.community import visible_announcements

bp = Blueprint("main", __name__)


@bp.route("/")
@login_required
def dashboard():
    uid = g.user["id"]
    data = {
        "announcements": visible_announcements(limit=5),
        "events": query("SELECT e.*, l.label AS category FROM event e JOIN lookup l ON l.id = e.category_id"
                        " WHERE e.start_at >= datetime('now', '-1 day') ORDER BY e.start_at LIMIT 5"),
        "notifications": query("SELECT * FROM notification WHERE user_id = ? ORDER BY id DESC LIMIT 5", (uid,)),
    }
    if g.get("student"):
        data["my_sections"] = query(
            "SELECT c.code, c.title, s.id AS section_id, s.schedule FROM enrollment e"
            " JOIN course_section s ON s.id = e.section_id JOIN course c ON c.id = s.course_id"
            " WHERE e.student_id = ? AND e.status = 'enrolled'", (g.student["id"],))
        data["due"] = query(
            "SELECT a.id, a.title, a.due_at, c.code FROM assessment a JOIN enrollment e ON e.section_id = a.section_id"
            " JOIN course_section s ON s.id = a.section_id JOIN course c ON c.id = s.course_id"
            " WHERE e.student_id = ? AND a.is_published = 1 AND a.due_at >= datetime('now')"
            " AND NOT EXISTS (SELECT 1 FROM submission x WHERE x.assessment_id = a.id AND x.student_id = e.student_id)"
            " ORDER BY a.due_at", (g.student["id"],))
    if g.get("staff"):
        data["teaching"] = query(
            "SELECT DISTINCT c.code, c.title, s.id AS section_id, s.schedule FROM course_section s"
            " JOIN course c ON c.id = s.course_id LEFT JOIN section_ta t ON t.section_id = s.id"
            " WHERE s.instructor_id = ? OR t.staff_id = ?", (g.staff["id"], g.staff["id"]))
    if "parent" in g.roles:
        data["children"] = query(
            "SELECT s.id, u.full_name, s.student_number FROM guardian_link gl JOIN student s ON s.id = gl.student_id"
            " JOIN app_user u ON u.id = s.user_id WHERE gl.parent_user_id = ? AND gl.is_verified = 1", (uid,))
    stats = {}
    for label, sql in [("Rooms", "SELECT COUNT(*) FROM room WHERE is_active=1"),
                       ("Pending bookings", "SELECT COUNT(*) FROM booking WHERE status='pending'"),
                       ("Open maintenance", "SELECT COUNT(*) FROM maintenance_request WHERE status IN ('open','in_progress')"),
                       ("Students", "SELECT COUNT(*) FROM student WHERE status='active'"),
                       ("Courses", "SELECT COUNT(*) FROM course WHERE is_active=1"),
                       ("Staff", "SELECT COUNT(*) FROM staff WHERE is_active=1"),
                       ("Pending leave", "SELECT COUNT(*) FROM leave_request WHERE status='pending'"),
                       ("New applications", "SELECT COUNT(*) FROM admission_application WHERE status IN ('submitted','under_review')")]:
        stats[label] = get_db().execute(sql).fetchone()[0]
    data["stats"] = stats
    return render_template("dashboard.html", **data)


@bp.route("/notifications")
@login_required
def notifications():
    rows = query("SELECT * FROM notification WHERE user_id = ? ORDER BY id DESC LIMIT 100", (g.user["id"],))
    execute("UPDATE notification SET is_read = 1 WHERE user_id = ?", (g.user["id"],))
    return render_template("notifications.html", rows=rows)


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        execute("UPDATE app_user SET phone = ? WHERE id = ?", (request.form.get("phone", "").strip(), g.user["id"]))
        return redirect(url_for("main.profile"))
    return render_template("profile.html")
