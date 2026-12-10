"""Staff module (Sprint 3).

* Professor & TA management: staff directory (contact, office hours,
  assigned courses), staff records, TA duties board.
* Performance tracking: performance reviews, public research publications,
  professional development activities.
* Payroll & HR integration: payslips, CSV payroll import from the HR system,
  leave requests with entitlement balance and approval, benefits.
"""
import csv
import io
from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .. import eav
from ..auth import has_role, hash_password, login_required, roles_required
from ..db import audit, get_db, lookup_options, notify, query

bp = Blueprint("staff", __name__, url_prefix="/staff")

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

STAFF_SQL = ("SELECT s.*, u.full_name, u.email, u.phone, l.label AS staff_type, l.code AS staff_type_code,"
             " d.name AS dept, d.code AS dept_code FROM staff s JOIN app_user u ON u.id = s.user_id"
             " JOIN lookup l ON l.id = s.staff_type_id LEFT JOIN department d ON d.id = s.department_id")


def _me_staff():
    return g.get("staff") or abort(403)


def _can_manage(staff_id):
    return has_role("hr") or (g.get("staff") and g.staff["id"] == staff_id)


# =========================================================================
# Directory & profiles
# =========================================================================
@bp.route("/directory")
@login_required
def directory():
    q = request.args.get("q", "").strip()
    dept = request.args.get("dept", type=int)
    sql = STAFF_SQL + " WHERE s.is_active = 1"
    params = []
    if request.args.get("scope", "academic") == "academic":
        sql += " AND l.code <> 'admin_staff'"
    if q:
        sql += " AND (u.full_name LIKE ? OR s.title LIKE ? OR u.email LIKE ?)"
        params += [f"%{q}%"] * 3
    if dept:
        sql += " AND s.department_id = ?"
        params.append(dept)
    rows = query(sql + " ORDER BY l.sort_order, u.full_name", params)
    hours = {}
    courses = {}
    for r in rows:
        hours[r["id"]] = query("SELECT * FROM office_hour WHERE staff_id = ? ORDER BY day_of_week, start_time", (r["id"],))
        courses[r["id"]] = query(
            "SELECT DISTINCT c.code, s.id AS section_id, CASE WHEN s.instructor_id = ? THEN 'Instructor' ELSE 'TA' END AS role"
            " FROM course_section s JOIN course c ON c.id = s.course_id JOIN term t ON t.id = s.term_id"
            " LEFT JOIN section_ta ta ON ta.section_id = s.id WHERE t.is_current = 1 AND (s.instructor_id = ? OR ta.staff_id = ?)",
            (r["id"], r["id"], r["id"]))
    return render_template("staff/directory.html", rows=rows, hours=hours, courses=courses, days=DAYS, q=q, dept=dept,
                           departments=query("SELECT * FROM department ORDER BY name"))


@bp.route("/<int:staff_id>")
@login_required
def profile(staff_id):
    s = query(STAFF_SQL + " WHERE s.id = ?", (staff_id,), one=True) or abort(404)
    return render_template(
        "staff/profile.html", s=s, days=DAYS, extra=eav.get_display("staff", staff_id), can_manage=_can_manage(staff_id),
        hours=query("SELECT * FROM office_hour WHERE staff_id = ? ORDER BY day_of_week, start_time", (staff_id,)),
        sections=query("SELECT DISTINCT c.code, c.title, s.id AS section_id, s.schedule, t.name AS term,"
                       " CASE WHEN s.instructor_id = ? THEN 'Instructor' ELSE 'Teaching Assistant' END AS role"
                       " FROM course_section s JOIN course c ON c.id = s.course_id JOIN term t ON t.id = s.term_id"
                       " LEFT JOIN section_ta ta ON ta.section_id = s.id WHERE s.instructor_id = ? OR ta.staff_id = ?",
                       (staff_id, staff_id, staff_id)),
        pubs=query("SELECT p.*, l.label AS ptype FROM research_publication p JOIN lookup l ON l.id = p.pub_type_id"
                   " WHERE p.staff_id = ? AND (p.is_public = 1 OR ?) ORDER BY p.year DESC", (staff_id, _can_manage(staff_id))))


@bp.route("/new", methods=["GET", "POST"])
@bp.route("/<int:staff_id>/edit", methods=["GET", "POST"])
@roles_required("hr")
def staff_form(staff_id=None):
    s = query(STAFF_SQL + " WHERE s.id = ?", (staff_id,), one=True) if staff_id else None
    errors = {}
    if request.method == "POST":
        f = request.form
        clean, errors = eav.validate("staff", f, staff_id)
        if not errors:
            db = get_db()
            if s:
                db.execute("UPDATE app_user SET full_name=?, email=?, phone=? WHERE id=?",
                           (f["full_name"].strip(), f["email"].strip(), f.get("phone"), s["user_id"]))
                db.execute("UPDATE staff SET staff_type_id=?, department_id=?, title=?, office_location=?, hire_date=?, is_active=?"
                           " WHERE id=?", (f["staff_type_id"], f.get("department_id") or None, f.get("title"),
                                           f.get("office_location"), f.get("hire_date") or None, 1 if f.get("is_active") else 0, staff_id))
            else:
                user_id = db.execute("INSERT INTO app_user(username, password_hash, full_name, email, phone) VALUES (?,?,?,?,?)",
                                     (f["username"].strip(), hash_password("changeme"), f["full_name"].strip(),
                                      f["email"].strip(), f.get("phone"))).lastrowid
                code = query("SELECT code FROM lookup WHERE id = ?", (f["staff_type_id"],), one=True)["code"]
                role = "ta" if code == "ta" else ("professor" if code != "admin_staff" else None)
                if role:
                    db.execute("INSERT INTO user_role(user_id, role_id) SELECT ?, id FROM role WHERE code = ?", (user_id, role))
                n = query("SELECT COUNT(*) c FROM staff", one=True)["c"] + 1
                while query("SELECT 1 FROM staff WHERE employee_number = ?", (f"EMP{n:04d}",), one=True):
                    n += 1
                staff_id = db.execute("INSERT INTO staff(user_id, employee_number, staff_type_id, department_id, title,"
                                      " office_location, hire_date) VALUES (?,?,?,?,?,?,?)",
                                      (user_id, f"EMP{n:04d}", f["staff_type_id"], f.get("department_id") or None,
                                       f.get("title"), f.get("office_location"), f.get("hire_date") or None)).lastrowid
            eav.save_values("staff", staff_id, clean)
            audit("save", "staff", staff_id)
            db.commit()
            flash("Staff record saved." + ("" if s else " Initial password: changeme"), "success")
            return redirect(url_for("staff.profile", staff_id=staff_id))
    return render_template("staff/staff_form.html", s=s, errors=errors, attrs=eav.attributes("staff"),
                           values=eav.get_values("staff", staff_id) if staff_id else {},
                           types=lookup_options("staff_type"), departments=query("SELECT * FROM department ORDER BY name"))


@bp.route("/<int:staff_id>/office-hours", methods=["POST"])
@login_required
def office_hours(staff_id):
    if not _can_manage(staff_id):
        abort(403)
    db = get_db()
    f = request.form
    if f.get("delete"):
        db.execute("DELETE FROM office_hour WHERE id = ? AND staff_id = ?", (int(f["delete"]), staff_id))
    else:
        db.execute("INSERT INTO office_hour(staff_id, day_of_week, start_time, end_time, location) VALUES (?,?,?,?,?)",
                   (staff_id, int(f["day_of_week"]), f["start_time"], f["end_time"], f.get("location")))
    db.commit()
    return redirect(url_for("staff.profile", staff_id=staff_id))


# =========================================================================
# TA duties
# =========================================================================
@bp.route("/ta", methods=["GET", "POST"])
@roles_required("professor", "ta")
def ta_board():
    me = _me_staff()
    db = get_db()
    if request.method == "POST":
        f = request.form
        if f.get("duty_id"):  # status change by TA (or instructor)
            duty = query("SELECT d.*, s.instructor_id FROM ta_duty d JOIN course_section s ON s.id = d.section_id WHERE d.id = ?",
                         (int(f["duty_id"]),), one=True) or abort(404)
            if me["id"] not in (duty["ta_staff_id"], duty["instructor_id"]) and not has_role():
                abort(403)
            db.execute("UPDATE ta_duty SET status = ? WHERE id = ?", (f["status"], duty["id"]))
            if duty["created_by"] and f["status"] == "done":
                notify(duty["created_by"], f"TA duty completed: {duty['title']}", url_for("staff.ta_board"))
        else:  # new duty by instructor
            sec = query("SELECT * FROM course_section WHERE id = ?", (int(f["section_id"]),), one=True) or abort(404)
            if sec["instructor_id"] != me["id"] and not has_role():
                abort(403)
            db.execute("INSERT INTO ta_duty(section_id, ta_staff_id, title, description, hours, due_date, created_by)"
                       " VALUES (?,?,?,?,?,?,?)", (sec["id"], int(f["ta_staff_id"]), f["title"].strip(), f.get("description"),
                                                   f.get("hours") or None, f.get("due_date") or None, g.user["id"]))
            ta_user = query("SELECT user_id FROM staff WHERE id = ?", (int(f["ta_staff_id"]),), one=True)
            notify(ta_user["user_id"], f"New TA duty: {f['title']}", url_for("staff.ta_board"))
        db.commit()
        return redirect(url_for("staff.ta_board"))
    duties = query("SELECT d.*, c.code, u.full_name AS ta_name FROM ta_duty d JOIN course_section s ON s.id = d.section_id"
                   " JOIN course c ON c.id = s.course_id JOIN staff st ON st.id = d.ta_staff_id JOIN app_user u ON u.id = st.user_id"
                   " WHERE d.ta_staff_id = ? OR s.instructor_id = ? ORDER BY d.status = 'done', d.due_date", (me["id"], me["id"]))
    my_sections = query("SELECT s.id, c.code, s.section_code FROM course_section s JOIN course c ON c.id = s.course_id"
                        " WHERE s.instructor_id = ?", (me["id"],))
    section_tas = query("SELECT t.section_id, st.id AS staff_id, u.full_name FROM section_ta t JOIN staff st ON st.id = t.staff_id"
                        " JOIN app_user u ON u.id = st.user_id JOIN course_section s ON s.id = t.section_id WHERE s.instructor_id = ?",
                        (me["id"],))
    assisting = query("SELECT s.id, c.code, c.title, s.section_code, u.full_name AS instructor FROM section_ta t"
                      " JOIN course_section s ON s.id = t.section_id JOIN course c ON c.id = s.course_id"
                      " LEFT JOIN staff i ON i.id = s.instructor_id LEFT JOIN app_user u ON u.id = i.user_id WHERE t.staff_id = ?", (me["id"],))
    return render_template("staff/ta_board.html", duties=duties, my_sections=my_sections, section_tas=section_tas, assisting=assisting)


# =========================================================================
# Performance tracking
# =========================================================================
@bp.route("/performance", methods=["GET", "POST"])
@login_required
def performance():
    db = get_db()
    if request.method == "POST":
        if not has_role("hr"):
            abort(403)
        f = request.form
        db.execute("INSERT INTO performance_review(staff_id, reviewer_id, period, teaching_score, research_score, service_score, comments)"
                   " VALUES (?,?,?,?,?,?,?)", (int(f["staff_id"]), g.user["id"], f["period"].strip(), int(f["teaching_score"]),
                                               int(f["research_score"]), int(f["service_score"]), f.get("comments")))
        notify(query("SELECT user_id FROM staff WHERE id = ?", (int(f["staff_id"]),), one=True)["user_id"],
               f"Your performance review for {f['period']} is available", url_for("staff.performance"))
        db.commit()
        flash("Review saved.", "success")
        return redirect(url_for("staff.performance"))
    sql = ("SELECT r.*, u.full_name, rv.full_name AS reviewer FROM performance_review r JOIN staff s ON s.id = r.staff_id"
           " JOIN app_user u ON u.id = s.user_id JOIN app_user rv ON rv.id = r.reviewer_id")
    if has_role("hr"):
        reviews = query(sql + " ORDER BY r.period DESC, u.full_name")
    else:
        reviews = query(sql + " WHERE r.staff_id = ? ORDER BY r.period DESC", (_me_staff()["id"],))
    summary = query("SELECT s.id, u.full_name, (SELECT COUNT(*) FROM research_publication p WHERE p.staff_id = s.id) AS pubs,"
                    " (SELECT COALESCE(SUM(hours),0) FROM professional_development d WHERE d.staff_id = s.id AND d.status = 'completed') AS pd_hours,"
                    " (SELECT overall_score FROM performance_review r WHERE r.staff_id = s.id ORDER BY period DESC LIMIT 1) AS last_score"
                    " FROM staff s JOIN app_user u ON u.id = s.user_id WHERE s.is_active = 1 ORDER BY u.full_name") if has_role("hr") else []
    return render_template("staff/performance.html", reviews=reviews, summary=summary,
                           staff=query(STAFF_SQL + " WHERE s.is_active = 1 ORDER BY u.full_name"), year=date.today().year)


@bp.route("/research", methods=["GET", "POST"])
@login_required
def research():
    db = get_db()
    if request.method == "POST":
        me = _me_staff()
        f = request.form
        db.execute("INSERT INTO research_publication(staff_id, title, pub_type_id, venue, year, doi, url, abstract, is_public)"
                   " VALUES (?,?,?,?,?,?,?,?,?)", (me["id"], f["title"].strip(), f["pub_type_id"], f.get("venue"), int(f["year"]),
                                                   f.get("doi") or None, f.get("url") or None, f.get("abstract"), 1 if f.get("is_public") else 0))
        db.commit()
        flash("Publication added.", "success")
        return redirect(url_for("staff.research"))
    q = request.args.get("q", "").strip()
    rows = query("SELECT p.*, u.full_name, s.id AS staff_id, l.label AS ptype, d.code AS dept FROM research_publication p"
                 " JOIN staff s ON s.id = p.staff_id JOIN app_user u ON u.id = s.user_id JOIN lookup l ON l.id = p.pub_type_id"
                 " LEFT JOIN department d ON d.id = s.department_id WHERE (p.is_public = 1 OR s.user_id = ?)"
                 + (" AND (p.title LIKE ? OR u.full_name LIKE ? OR p.venue LIKE ?)" if q else "") + " ORDER BY p.year DESC, p.title",
                 (g.user["id"], *([f"%{q}%"] * 3 if q else [])))
    return render_template("staff/research.html", rows=rows, q=q, types=lookup_options("publication_type"), year=date.today().year)


@bp.route("/development", methods=["GET", "POST"])
@login_required
def development():
    db = get_db()
    if request.method == "POST":
        f = request.form
        if f.get("pd_id"):
            pd = query("SELECT * FROM professional_development WHERE id = ?", (int(f["pd_id"]),), one=True) or abort(404)
            if not _can_manage(pd["staff_id"]):
                abort(403)
            db.execute("UPDATE professional_development SET status = ? WHERE id = ?", (f["status"], pd["id"]))
        else:
            me = _me_staff()
            db.execute("INSERT INTO professional_development(staff_id, title, provider, start_date, end_date, hours, status)"
                       " VALUES (?,?,?,?,?,?,?)", (me["id"], f["title"].strip(), f.get("provider"), f["start_date"],
                                                   f.get("end_date") or None, f.get("hours") or None, f.get("status", "planned")))
        db.commit()
        return redirect(url_for("staff.development"))
    sql = ("SELECT p.*, u.full_name FROM professional_development p JOIN staff s ON s.id = p.staff_id"
           " JOIN app_user u ON u.id = s.user_id")
    rows = query(sql + " ORDER BY p.start_date DESC") if has_role("hr") else \
        query(sql + " WHERE p.staff_id = ? ORDER BY p.start_date DESC", (_me_staff()["id"],))
    return render_template("staff/development.html", rows=rows)


# =========================================================================
# Payroll & HR
# =========================================================================
@bp.route("/payroll", methods=["GET", "POST"])
@login_required
def payroll():
    db = get_db()
    if request.method == "POST":
        if not has_role("hr"):
            abort(403)
        f = request.form
        if request.files.get("csv_file") and request.files["csv_file"].filename:
            # HR-system integration: import a payroll export (employee_number,period,gross,allowances,deductions,paid_on)
            text = request.files["csv_file"].read().decode("utf-8-sig")
            imported, errors = 0, []
            for i, row in enumerate(csv.DictReader(io.StringIO(text)), start=2):
                st = query("SELECT id FROM staff WHERE employee_number = ?", ((row.get("employee_number") or "").strip(),), one=True)
                if not st:
                    errors.append(f"line {i}: unknown employee {row.get('employee_number')}")
                    continue
                try:
                    db.execute("INSERT INTO payroll_record(staff_id, period, gross, allowances, deductions, paid_on, source)"
                               " VALUES (?,?,?,?,?,?,'hr_import') ON CONFLICT(staff_id, period) DO UPDATE SET gross=excluded.gross,"
                               " allowances=excluded.allowances, deductions=excluded.deductions, paid_on=excluded.paid_on, source='hr_import'",
                               (st["id"], row["period"].strip(), float(row["gross"]), float(row.get("allowances") or 0),
                                float(row.get("deductions") or 0), (row.get("paid_on") or "").strip() or None))
                    imported += 1
                except Exception as exc:  # noqa: BLE001 - report the line and keep importing
                    errors.append(f"line {i}: {exc}")
            db.commit()
            flash(f"Imported {imported} payroll record(s)." + (" Errors: " + "; ".join(errors) if errors else ""),
                  "error" if errors else "success")
        else:
            db.execute("INSERT INTO payroll_record(staff_id, period, gross, allowances, deductions, paid_on) VALUES (?,?,?,?,?,?)",
                       (int(f["staff_id"]), f["period"], float(f["gross"]), float(f.get("allowances") or 0),
                        float(f.get("deductions") or 0), f.get("paid_on") or None))
            db.commit()
            flash("Payroll record added.", "success")
        return redirect(url_for("staff.payroll"))
    sql = ("SELECT p.*, u.full_name, s.employee_number FROM payroll_record p JOIN staff s ON s.id = p.staff_id"
           " JOIN app_user u ON u.id = s.user_id")
    rows = query(sql + " ORDER BY p.period DESC, u.full_name") if has_role("hr") else \
        query(sql + " WHERE p.staff_id = ? ORDER BY p.period DESC", (_me_staff()["id"],))
    return render_template("staff/payroll.html", rows=rows, staff=query(STAFF_SQL + " WHERE s.is_active=1 ORDER BY u.full_name"))


@bp.route("/payroll/<int:record_id>")
@login_required
def payslip(record_id):
    p = query("SELECT p.*, u.full_name, s.employee_number, s.title, d.name AS dept FROM payroll_record p JOIN staff s ON s.id = p.staff_id"
              " JOIN app_user u ON u.id = s.user_id LEFT JOIN department d ON d.id = s.department_id WHERE p.id = ?",
              (record_id,), one=True) or abort(404)
    if not _can_manage(p["staff_id"]):
        abort(403)
    return render_template("staff/payslip.html", p=p)


def leave_balance(staff_id, year=None):
    year = str(year or date.today().year)
    return query("SELECT t.*, COALESCE((SELECT SUM(days) FROM leave_request l WHERE l.staff_id = ? AND l.leave_type_id = t.id"
                 " AND l.status = 'approved' AND strftime('%Y', l.start_date) = ?), 0) AS used,"
                 " COALESCE((SELECT SUM(days) FROM leave_request l WHERE l.staff_id = ? AND l.leave_type_id = t.id"
                 " AND l.status = 'pending' AND strftime('%Y', l.start_date) = ?), 0) AS pending FROM leave_type t ORDER BY t.id",
                 (staff_id, year, staff_id, year))


@bp.route("/leave", methods=["GET", "POST"])
@login_required
def leave():
    db = get_db()
    if request.method == "POST":
        f = request.form
        if f.get("leave_id"):  # decision / cancel
            lr = query("SELECT l.*, s.user_id FROM leave_request l JOIN staff s ON s.id = l.staff_id WHERE l.id = ?",
                       (int(f["leave_id"]),), one=True) or abort(404)
            status = f["status"]
            if status == "cancelled":
                if lr["user_id"] != g.user["id"]:
                    abort(403)
            elif not has_role("hr") or lr["user_id"] == g.user["id"]:
                abort(403)
            db.execute("UPDATE leave_request SET status = ?, decided_by = ?, decided_at = datetime('now') WHERE id = ?",
                       (status, g.user["id"], lr["id"]))
            if status != "cancelled":
                notify(lr["user_id"], f"Your leave request ({lr['start_date']} - {lr['end_date']}) was {status}", url_for("staff.leave"))
        else:
            me = _me_staff()
            db.execute("INSERT INTO leave_request(staff_id, leave_type_id, start_date, end_date, reason) VALUES (?,?,?,?,?)",
                       (me["id"], int(f["leave_type_id"]), f["start_date"], f["end_date"], f.get("reason")))
            for u in query("SELECT ur.user_id FROM user_role ur JOIN role r ON r.id = ur.role_id WHERE r.code = 'hr'"):
                notify(u["user_id"], f"Leave request from {g.user['full_name']}", url_for("staff.leave"))
            flash("Leave request submitted.", "success")
        db.commit()
        return redirect(url_for("staff.leave"))
    me = g.get("staff")
    mine = query("SELECT l.*, t.name AS type_name FROM leave_request l JOIN leave_type t ON t.id = l.leave_type_id"
                 " WHERE l.staff_id = ? ORDER BY l.start_date DESC", (me["id"],)) if me else []
    pending = query("SELECT l.*, t.name AS type_name, u.full_name FROM leave_request l JOIN leave_type t ON t.id = l.leave_type_id"
                    " JOIN staff s ON s.id = l.staff_id JOIN app_user u ON u.id = s.user_id ORDER BY l.status <> 'pending', l.start_date DESC"
                    ) if has_role("hr") else []
    return render_template("staff/leave.html", mine=mine, pending=pending, balance=leave_balance(me["id"]) if me else [],
                           types=query("SELECT * FROM leave_type ORDER BY id"))


@bp.route("/benefits", methods=["GET", "POST"])
@login_required
def benefits():
    db = get_db()
    me = g.get("staff")
    if request.method == "POST":
        f = request.form
        target = int(f.get("staff_id") or (me["id"] if me else 0))
        if not _can_manage(target):
            abort(403)
        if f.get("remove"):
            db.execute("DELETE FROM staff_benefit WHERE staff_id = ? AND benefit_id = ?", (target, int(f["remove"])))
        else:
            db.execute("INSERT INTO staff_benefit(staff_id, benefit_id, coverage_level) VALUES (?,?,?)",
                       (target, int(f["benefit_id"]), f.get("coverage_level", "individual")))
        db.commit()
        return redirect(url_for("staff.benefits"))
    mine = query("SELECT b.*, sb.coverage_level, sb.enrolled_on FROM staff_benefit sb JOIN benefit b ON b.id = sb.benefit_id"
                 " WHERE sb.staff_id = ?", (me["id"],)) if me else []
    everyone = query("SELECT u.full_name, b.name, sb.coverage_level, sb.enrolled_on FROM staff_benefit sb"
                     " JOIN benefit b ON b.id = sb.benefit_id JOIN staff s ON s.id = sb.staff_id JOIN app_user u ON u.id = s.user_id"
                     " ORDER BY u.full_name") if has_role("hr") else []
    return render_template("staff/benefits.html", mine=mine, everyone=everyone, catalog=query("SELECT * FROM benefit ORDER BY name"),
                           enrolled_ids={b["id"] for b in mine})
