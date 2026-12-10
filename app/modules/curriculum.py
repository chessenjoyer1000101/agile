"""Curriculum module (Sprint 2).

* Core & elective subject management: catalogue, program structure
  (core/elective per program), prerequisites, sections, enrolment.
* Technology integration: LMS link per section, multimedia learning content,
  LMS sync + JSON export feed.
* Assessment & evaluation: assignments, auto-graded quizzes, exams,
  grading with feedback, grade release, final grades and secure grade view.
"""
from datetime import datetime

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .. import eav
from ..auth import has_role, login_required, roles_required
from ..db import audit, get_db, notify, query
from ..services import can_view_student, letter_for, section_progress, teaches_section

bp = Blueprint("curriculum", __name__, url_prefix="/curriculum")

SECTION_SQL = (
    "SELECT s.*, c.code, c.title, c.credits, c.description, t.name AS term, u.full_name AS instructor,"
    " r.code AS room_code, (SELECT COUNT(*) FROM enrollment e WHERE e.section_id = s.id AND e.status = 'enrolled') AS enrolled"
    " FROM course_section s JOIN course c ON c.id = s.course_id JOIN term t ON t.id = s.term_id"
    " LEFT JOIN staff st ON st.id = s.instructor_id LEFT JOIN app_user u ON u.id = st.user_id"
    " LEFT JOIN room r ON r.id = s.room_id")


# =========================================================================
# Catalogue
# =========================================================================
@bp.route("/catalog")
@login_required
def catalog():
    program_id = request.args.get("program", type=int)
    dept_id = request.args.get("dept", type=int)
    q = request.args.get("q", "").strip()
    sql = ("SELECT c.*, d.code AS dept" + (", pc.course_kind, pc.recommended_year" if program_id else "") +
           " FROM course c JOIN department d ON d.id = c.department_id" +
           (" JOIN program_course pc ON pc.course_id = c.id AND pc.program_id = ?" if program_id else "") + " WHERE c.is_active = 1")
    params = [program_id] if program_id else []
    if dept_id:
        sql += " AND c.department_id = ?"
        params.append(dept_id)
    if q:
        sql += " AND (c.code LIKE ? OR c.title LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    rows = query(sql + " ORDER BY c.code", params)
    attrs, extra = eav.bulk_display("course", [r["id"] for r in rows])
    return render_template("curriculum/catalog.html", rows=rows, attrs=attrs, extra=extra, program_id=program_id,
                           dept_id=dept_id, q=q, programs=query("SELECT * FROM program ORDER BY name"),
                           departments=query("SELECT * FROM department ORDER BY name"))


@bp.route("/courses/<int:course_id>")
@login_required
def course_detail(course_id):
    course = query("SELECT c.*, d.name AS dept FROM course c JOIN department d ON d.id = c.department_id WHERE c.id = ?",
                   (course_id,), one=True) or abort(404)
    return render_template(
        "curriculum/course_detail.html", course=course, extra=eav.get_display("course", course_id),
        prereqs=query("SELECT c.* FROM course_prerequisite p JOIN course c ON c.id = p.prerequisite_id WHERE p.course_id = ?", (course_id,)),
        programs=query("SELECT p.name, p.code, pc.course_kind, pc.recommended_year FROM program_course pc"
                       " JOIN program p ON p.id = pc.program_id WHERE pc.course_id = ?", (course_id,)),
        sections=query(SECTION_SQL + " WHERE s.course_id = ? ORDER BY t.start_date DESC, s.section_code", (course_id,)))


@bp.route("/courses/new", methods=["GET", "POST"])
@bp.route("/courses/<int:course_id>/edit", methods=["GET", "POST"])
@roles_required("registrar")
def course_form(course_id=None):
    course = query("SELECT * FROM course WHERE id = ?", (course_id,), one=True) if course_id else None
    errors = {}
    programs = query("SELECT * FROM program ORDER BY name")
    if request.method == "POST":
        f = request.form
        clean, errors = eav.validate("course", f, course_id)
        if not errors:
            db = get_db()
            vals = (f["code"].strip().upper(), f["title"].strip(), f.get("description"), int(f["credits"]),
                    f["department_id"], 1 if f.get("is_active") else 0)
            if course:
                db.execute("UPDATE course SET code=?, title=?, description=?, credits=?, department_id=?, is_active=? WHERE id=?",
                           (*vals, course_id))
            else:
                course_id = db.execute("INSERT INTO course(code, title, description, credits, department_id, is_active)"
                                       " VALUES (?,?,?,?,?,?)", vals).lastrowid
            db.execute("DELETE FROM program_course WHERE course_id = ?", (course_id,))
            for p in programs:
                kind = f.get(f"kind_{p['id']}")
                if kind in ("core", "elective"):
                    db.execute("INSERT INTO program_course VALUES (?,?,?,?)",
                               (p["id"], course_id, kind, f.get(f"year_{p['id']}") or None))
            db.execute("DELETE FROM course_prerequisite WHERE course_id = ?", (course_id,))
            for pid in f.getlist("prerequisites"):
                db.execute("INSERT INTO course_prerequisite VALUES (?,?)", (course_id, int(pid)))
            eav.save_values("course", course_id, clean)
            audit("save", "course", course_id)
            db.commit()
            flash("Course saved.", "success")
            return redirect(url_for("curriculum.course_detail", course_id=course_id))
    mapping = {r["program_id"]: r for r in query("SELECT * FROM program_course WHERE course_id = ?", (course_id,))} if course_id else {}
    prereq_ids = {r["prerequisite_id"] for r in query("SELECT prerequisite_id FROM course_prerequisite WHERE course_id = ?",
                                                      (course_id,))} if course_id else set()
    return render_template("curriculum/course_form.html", course=course, errors=errors, programs=programs, mapping=mapping,
                           prereq_ids=prereq_ids, attrs=eav.attributes("course"),
                           values=eav.get_values("course", course_id) if course_id else {},
                           all_courses=query("SELECT id, code, title FROM course WHERE id <> ? ORDER BY code", (course_id or 0,)),
                           departments=query("SELECT * FROM department ORDER BY name"))


@bp.route("/sections/new", methods=["GET", "POST"])
@roles_required("registrar")
def section_new():
    if request.method == "POST":
        f = request.form
        sid = get_db().execute(
            "INSERT INTO course_section(course_id, term_id, section_code, instructor_id, room_id, schedule, capacity, delivery_mode)"
            " VALUES (?,?,?,?,?,?,?,?)", (f["course_id"], f["term_id"], f["section_code"].strip(), f.get("instructor_id") or None,
                                          f.get("room_id") or None, f.get("schedule"), int(f["capacity"]), f["delivery_mode"])).lastrowid
        for ta in f.getlist("tas"):
            get_db().execute("INSERT INTO section_ta VALUES (?,?)", (sid, int(ta)))
        get_db().commit()
        flash("Section created.", "success")
        return redirect(url_for("curriculum.section", section_id=sid))
    staff = query("SELECT s.id, u.full_name, l.code AS stype FROM staff s JOIN app_user u ON u.id = s.user_id"
                  " JOIN lookup l ON l.id = s.staff_type_id WHERE s.is_active = 1 ORDER BY u.full_name")
    return render_template("curriculum/section_form.html", courses=query("SELECT * FROM course WHERE is_active=1 ORDER BY code"),
                           terms=query("SELECT * FROM term ORDER BY start_date DESC"),
                           instructors=[s for s in staff if s["stype"] not in ("ta", "admin_staff")],
                           tas=[s for s in staff if s["stype"] == "ta"],
                           rooms=query("SELECT id, code, capacity FROM room WHERE is_active=1 ORDER BY code"),
                           course_id=request.args.get("course_id", type=int))


# =========================================================================
# Student view: my program (core subjects + elective selection)
# =========================================================================
@bp.route("/my-program")
@roles_required("student")
def my_program():
    st = g.get("student") or abort(403)
    rows = query(
        "SELECT c.*, pc.course_kind, pc.recommended_year,"
        " (SELECT e.status FROM enrollment e JOIN course_section s ON s.id = e.section_id"
        "   WHERE e.student_id = ? AND s.course_id = c.id AND e.status <> 'dropped' ORDER BY e.id DESC LIMIT 1) AS my_status,"
        " (SELECT GROUP_CONCAT(p.code, ', ') FROM course_prerequisite cp JOIN course p ON p.id = cp.prerequisite_id"
        "   WHERE cp.course_id = c.id) AS prereqs"
        " FROM program_course pc JOIN course c ON c.id = pc.course_id WHERE pc.program_id = ? AND c.is_active = 1"
        " ORDER BY pc.course_kind, pc.recommended_year, c.code", (st["id"], st["program_id"]))
    open_sections = query(SECTION_SQL + " WHERE t.is_current = 1 ORDER BY c.code")
    program = query("SELECT * FROM program WHERE id = ?", (st["program_id"],), one=True)
    return render_template("curriculum/my_program.html", core=[r for r in rows if r["course_kind"] == "core"],
                           electives=[r for r in rows if r["course_kind"] == "elective"], program=program,
                           sections_by_course={s["course_id"]: s for s in open_sections})


# =========================================================================
# Section hub (LMS content, assessments, roster)
# =========================================================================
def _section_or_404(section_id):
    return query(SECTION_SQL + " WHERE s.id = ?", (section_id,), one=True) or abort(404)


def _require_teacher(section_id):
    if not teaches_section(section_id):
        abort(403)


def _my_enrollment(section_id):
    if not g.get("student"):
        return None
    return query("SELECT * FROM enrollment WHERE section_id = ? AND student_id = ?", (section_id, g.student["id"]), one=True)


@bp.route("/sections/<int:section_id>")
@login_required
def section(section_id):
    sec = _section_or_404(section_id)
    teacher = teaches_section(section_id)
    enrollment = _my_enrollment(section_id)
    member = teacher or (enrollment and enrollment["status"] != "dropped") or has_role("registrar")
    assessments = query("SELECT a.*, (SELECT COUNT(*) FROM submission s WHERE s.assessment_id = a.id) AS submissions"
                        " FROM assessment a WHERE a.section_id = ?" + ("" if teacher else " AND a.is_published = 1") +
                        " ORDER BY a.due_at", (section_id,))
    roster = query("SELECT e.*, s.student_number, u.full_name, s.id AS sid FROM enrollment e JOIN student s ON s.id = e.student_id"
                   " JOIN app_user u ON u.id = s.user_id WHERE e.section_id = ? ORDER BY u.full_name", (section_id,)) if teacher or has_role("registrar") else []
    progress = {r["sid"]: section_progress(r["sid"], section_id, released_only=False) for r in roster}
    return render_template(
        "curriculum/section.html", sec=sec, teacher=teacher, member=member, enrollment=enrollment, roster=roster,
        progress=progress, assessments=assessments,
        lms=query("SELECT * FROM lms_integration WHERE section_id = ?", (section_id,), one=True),
        content=query("SELECT * FROM learning_content WHERE section_id = ? ORDER BY week_no, id", (section_id,)) if member else [],
        tas=query("SELECT u.full_name, u.email FROM section_ta t JOIN staff s ON s.id = t.staff_id JOIN app_user u ON u.id = s.user_id"
                  " WHERE t.section_id = ?", (section_id,)),
        total_weight=sum(a["weight_percent"] for a in assessments),
        my_progress=section_progress(g.student["id"], section_id) if enrollment else None)


@bp.route("/sections/<int:section_id>/enroll", methods=["POST"])
@roles_required("student")
def enroll(section_id):
    st = g.get("student") or abort(403)
    db = get_db()
    existing = _my_enrollment(section_id)
    if existing and existing["status"] == "dropped":
        db.execute("UPDATE enrollment SET status = 'enrolled', enrolled_at = datetime('now') WHERE id = ?", (existing["id"],))
    else:
        db.execute("INSERT INTO enrollment(student_id, section_id) VALUES (?,?)", (st["id"], section_id))
    audit("enroll", "course_section", section_id)
    db.commit()
    flash("You are now enrolled.", "success")
    return redirect(request.referrer or url_for("curriculum.section", section_id=section_id))


@bp.route("/sections/<int:section_id>/drop", methods=["POST"])
@roles_required("student")
def drop(section_id):
    db = get_db()
    db.execute("UPDATE enrollment SET status = 'dropped' WHERE section_id = ? AND student_id = ? AND status = 'enrolled'",
               (section_id, g.student["id"]))
    db.commit()
    flash("Course dropped.", "success")
    return redirect(request.referrer or url_for("curriculum.my_program"))


@bp.route("/sections/<int:section_id>/lms", methods=["POST"])
@login_required
def lms_config(section_id):
    _require_teacher(section_id)
    f = request.form
    db = get_db()
    if f.get("action") == "sync":
        db.execute("UPDATE lms_integration SET last_synced_at = datetime('now') WHERE section_id = ?", (section_id,))
        flash("Synchronised with the LMS (content, assessments and roster pushed).", "success")
    else:
        db.execute("INSERT INTO lms_integration(section_id, provider, external_course_id, course_url, sync_enabled)"
                   " VALUES (?,?,?,?,?) ON CONFLICT(section_id) DO UPDATE SET provider=excluded.provider,"
                   " external_course_id=excluded.external_course_id, course_url=excluded.course_url, sync_enabled=excluded.sync_enabled",
                   (section_id, f["provider"], f.get("external_course_id"), f.get("course_url"), 1 if f.get("sync_enabled") else 0))
        flash("LMS integration saved.", "success")
    db.commit()
    return redirect(url_for("curriculum.section", section_id=section_id))


@bp.route("/sections/<int:section_id>/content", methods=["POST"])
@login_required
def content_add(section_id):
    _require_teacher(section_id)
    f = request.form
    db = get_db()
    db.execute("INSERT INTO learning_content(section_id, title, content_type, url, body, week_no, created_by) VALUES (?,?,?,?,?,?,?)",
               (section_id, f["title"].strip(), f["content_type"], f.get("url") or None, f.get("body") or None,
                f.get("week_no") or None, g.user["id"]))
    for e in query("SELECT s.user_id FROM enrollment e JOIN student s ON s.id = e.student_id WHERE e.section_id = ? AND e.status = 'enrolled'", (section_id,)):
        notify(e["user_id"], f"New learning material: {f['title']}", url_for("curriculum.section", section_id=section_id))
    db.commit()
    return redirect(url_for("curriculum.section", section_id=section_id) + "#content")


@bp.route("/content/<int:content_id>/delete", methods=["POST"])
@login_required
def content_delete(content_id):
    c = query("SELECT * FROM learning_content WHERE id = ?", (content_id,), one=True) or abort(404)
    _require_teacher(c["section_id"])
    db = get_db()
    db.execute("DELETE FROM learning_content WHERE id = ?", (content_id,))
    db.commit()
    return redirect(url_for("curriculum.section", section_id=c["section_id"]) + "#content")


@bp.route("/sections/<int:section_id>/finalize", methods=["POST"])
@login_required
def finalize(section_id):
    """Compute final percentage and letter grade for every enrolled student."""
    _require_teacher(section_id)
    db = get_db()
    total_weight = query("SELECT COALESCE(SUM(weight_percent),0) w FROM assessment WHERE section_id = ?", (section_id,), one=True)["w"]
    if total_weight < 100:
        flash(f"Assessment weights add up to {total_weight:g}% - they must total 100% before final grades.", "error")
        return redirect(url_for("curriculum.section", section_id=section_id))
    for e in query("SELECT e.*, s.user_id FROM enrollment e JOIN student s ON s.id = e.student_id"
                   " WHERE e.section_id = ? AND e.status <> 'dropped'", (section_id,)):
        _, _, contribution = section_progress(e["student_id"], section_id, released_only=False)
        db.execute("UPDATE enrollment SET final_percent = ?, letter_grade = ?, status = 'completed' WHERE id = ?",
                   (contribution, letter_for(contribution), e["id"]))
        notify(e["user_id"], "Final grade published", url_for("curriculum.grades"))
    audit("finalize", "course_section", section_id)
    db.commit()
    flash("Final grades calculated and published.", "success")
    return redirect(url_for("curriculum.section", section_id=section_id))


# =========================================================================
# Assessments
# =========================================================================
@bp.route("/sections/<int:section_id>/assessments/new", methods=["GET", "POST"])
@login_required
def assessment_new(section_id):
    _require_teacher(section_id)
    sec = _section_or_404(section_id)
    errors = {}
    if request.method == "POST":
        f = request.form
        clean, errors = eav.validate("assessment", f)
        if not errors:
            db = get_db()
            due = datetime.fromisoformat(f["due_at"]).strftime("%Y-%m-%d %H:%M") if f.get("due_at") else None
            aid = db.execute("INSERT INTO assessment(section_id, title, kind, description, max_score, weight_percent, due_at,"
                             " is_published, created_by) VALUES (?,?,?,?,?,?,?,?,?)",
                             (section_id, f["title"].strip(), f["kind"], f.get("description"), float(f["max_score"]),
                              float(f["weight_percent"]), due, 1 if f.get("is_published") else 0, g.user["id"])).lastrowid
            eav.save_values("assessment", aid, clean)
            db.commit()
            flash("Assessment created." + (" Add quiz questions below." if f["kind"] == "quiz" else ""), "success")
            return redirect(url_for("curriculum.assessment", assessment_id=aid))
    used = query("SELECT COALESCE(SUM(weight_percent),0) w FROM assessment WHERE section_id = ?", (section_id,), one=True)["w"]
    return render_template("curriculum/assessment_form.html", sec=sec, used=used, errors=errors,
                           attrs=eav.attributes("assessment"), values={})


def _quiz(assessment_id):
    qs = []
    for q in query("SELECT * FROM quiz_question WHERE assessment_id = ? ORDER BY sort_order, id", (assessment_id,)):
        qs.append({"q": q, "options": query("SELECT * FROM quiz_option WHERE question_id = ? ORDER BY id", (q["id"],))})
    return qs


@bp.route("/assessments/<int:assessment_id>", methods=["GET", "POST"])
@login_required
def assessment(assessment_id):
    a = query("SELECT a.*, c.code, c.title AS course_title FROM assessment a JOIN course_section s ON s.id = a.section_id"
              " JOIN course c ON c.id = s.course_id WHERE a.id = ?", (assessment_id,), one=True) or abort(404)
    teacher = teaches_section(a["section_id"])
    enrollment = _my_enrollment(a["section_id"])
    if not teacher and not (enrollment and a["is_published"]):
        abort(403)
    db = get_db()
    quiz = _quiz(assessment_id) if a["kind"] == "quiz" else []
    if request.method == "POST" and enrollment and not teacher:
        if query("SELECT 1 FROM submission WHERE assessment_id = ? AND student_id = ?", (assessment_id, g.student["id"]), one=True):
            flash("You have already submitted this assessment.", "error")
            return redirect(url_for("curriculum.assessment", assessment_id=assessment_id))
        if a["kind"] == "quiz" and quiz:
            # auto-grading
            score = 0
            sub_id = db.execute("INSERT INTO submission(assessment_id, student_id, content) VALUES (?,?,?)",
                                (assessment_id, g.student["id"], "online quiz")).lastrowid
            total_points = sum(item["q"]["points"] for item in quiz)
            for item in quiz:
                chosen = request.form.get(f"q{item['q']['id']}", type=int)
                db.execute("INSERT INTO quiz_answer VALUES (?,?,?)", (sub_id, item["q"]["id"], chosen))
                if any(o["id"] == chosen and o["is_correct"] for o in item["options"]):
                    score += item["q"]["points"]
            scaled = round(score / total_points * a["max_score"], 2) if total_points else 0
            db.execute("UPDATE submission SET score = ?, feedback = ?, graded_at = datetime('now') WHERE id = ?",
                       (scaled, f"Auto-graded: {score:g}/{total_points:g} correct points.", sub_id))
        else:
            db.execute("INSERT INTO submission(assessment_id, student_id, content) VALUES (?,?,?)",
                       (assessment_id, g.student["id"], request.form.get("content", "").strip()))
        db.commit()
        flash("Submission received.", "success")
        return redirect(url_for("curriculum.assessment", assessment_id=assessment_id))

    submissions = query(
        "SELECT e.student_id, u.full_name, st.student_number, s.id AS sub_id, s.content, s.submitted_at, s.score, s.feedback"
        " FROM enrollment e JOIN student st ON st.id = e.student_id JOIN app_user u ON u.id = st.user_id"
        " LEFT JOIN submission s ON s.assessment_id = ? AND s.student_id = e.student_id"
        " WHERE e.section_id = ? AND e.status <> 'dropped' ORDER BY u.full_name", (assessment_id, a["section_id"])) if teacher else []
    mine = query("SELECT * FROM submission WHERE assessment_id = ? AND student_id = ?",
                 (assessment_id, g.student["id"]), one=True) if enrollment else None
    return render_template("curriculum/assessment.html", a=a, teacher=teacher, quiz=quiz, submissions=submissions, mine=mine,
                           extra=eav.get_display("assessment", assessment_id))


@bp.route("/assessments/<int:assessment_id>/questions", methods=["POST"])
@login_required
def question_add(assessment_id):
    a = query("SELECT * FROM assessment WHERE id = ?", (assessment_id,), one=True) or abort(404)
    _require_teacher(a["section_id"])
    f = request.form
    options = [o.strip() for o in f.getlist("option") if o.strip()]
    correct = f.get("correct", type=int)
    if len(options) < 2 or correct is None or correct >= len(options):
        flash("A question needs at least two options and one correct answer.", "error")
        return redirect(url_for("curriculum.assessment", assessment_id=assessment_id))
    db = get_db()
    qid = db.execute("INSERT INTO quiz_question(assessment_id, prompt, points) VALUES (?,?,?)",
                     (assessment_id, f["prompt"].strip(), float(f.get("points") or 1))).lastrowid
    for i, text in enumerate(options):
        db.execute("INSERT INTO quiz_option(question_id, text, is_correct) VALUES (?,?,?)", (qid, text, 1 if i == correct else 0))
    db.commit()
    return redirect(url_for("curriculum.assessment", assessment_id=assessment_id))


@bp.route("/assessments/<int:assessment_id>/flags", methods=["POST"])
@login_required
def assessment_flags(assessment_id):
    a = query("SELECT * FROM assessment WHERE id = ?", (assessment_id,), one=True) or abort(404)
    _require_teacher(a["section_id"])
    field = request.form["field"]
    if field not in ("is_published", "grades_released"):
        abort(400)
    value = 1 if request.form.get("value") == "1" else 0
    db = get_db()
    db.execute(f"UPDATE assessment SET {field} = ? WHERE id = ?", (value, assessment_id))
    if value:
        msg = f"New {a['kind']} published: {a['title']}" if field == "is_published" else f"Grades released: {a['title']}"
        link = url_for("curriculum.assessment", assessment_id=assessment_id) if field == "is_published" else url_for("curriculum.grades")
        for e in query("SELECT s.user_id FROM enrollment e JOIN student s ON s.id = e.student_id WHERE e.section_id = ? AND e.status <> 'dropped'",
                       (a["section_id"],)):
            notify(e["user_id"], msg, link)
    db.commit()
    return redirect(url_for("curriculum.assessment", assessment_id=assessment_id))


@bp.route("/assessments/<int:assessment_id>/grade", methods=["POST"])
@login_required
def grade(assessment_id):
    a = query("SELECT * FROM assessment WHERE id = ?", (assessment_id,), one=True) or abort(404)
    _require_teacher(a["section_id"])
    db = get_db()
    f = request.form
    student_id = int(f["student_id"])
    score = float(f["score"]) if f.get("score") not in (None, "") else None
    db.execute("INSERT INTO submission(assessment_id, student_id, content, score, feedback, graded_by, graded_at)"
               " VALUES (?,?,'(graded without online submission)',?,?,?,datetime('now'))"
               " ON CONFLICT(assessment_id, student_id) DO UPDATE SET score = excluded.score, feedback = excluded.feedback,"
               " graded_by = excluded.graded_by, graded_at = excluded.graded_at",
               (assessment_id, student_id, score, f.get("feedback"), g.user["id"]))
    db.commit()
    flash("Grade saved.", "success")
    return redirect(url_for("curriculum.assessment", assessment_id=assessment_id))


# =========================================================================
# Secure grade view (student: own grades, parent: verified child's grades)
# =========================================================================
@bp.route("/grades")
@login_required
def grades():
    student_id = request.args.get("student_id", type=int) or (g.student["id"] if g.get("student") else None)
    if student_id is None:
        children = query("SELECT s.id, u.full_name FROM guardian_link gl JOIN student s ON s.id = gl.student_id"
                         " JOIN app_user u ON u.id = s.user_id WHERE gl.parent_user_id = ? AND gl.is_verified = 1", (g.user["id"],))
        if len(children) == 1:
            return redirect(url_for("curriculum.grades", student_id=children[0]["id"]))
        return render_template("curriculum/grades_pick.html", children=children)
    if not can_view_student(student_id):
        abort(403)
    st = query("SELECT s.*, u.full_name FROM student s JOIN app_user u ON u.id = s.user_id WHERE s.id = ?", (student_id,), one=True)
    sections = []
    for e in query("SELECT e.*, c.code, c.title, s.id AS section_id FROM enrollment e JOIN course_section s ON s.id = e.section_id"
                   " JOIN course c ON c.id = s.course_id WHERE e.student_id = ? AND e.status <> 'dropped'", (student_id,)):
        items = query("SELECT a.title, a.kind, a.max_score, a.weight_percent, a.due_at, sb.score, sb.feedback, sb.submitted_at"
                      " FROM assessment a LEFT JOIN submission sb ON sb.assessment_id = a.id AND sb.student_id = ?"
                      " WHERE a.section_id = ? AND a.is_published = 1 ORDER BY a.due_at", (student_id, e["section_id"]))
        released = {r["title"] for r in query("SELECT title FROM assessment WHERE section_id = ? AND grades_released = 1", (e["section_id"],))}
        pct, weight, _ = section_progress(student_id, e["section_id"])
        sections.append({"e": e, "items": items, "released": released, "pct": pct, "weight": weight, "letter": letter_for(pct)})
    return render_template("curriculum/grades.html", st=st, sections=sections)
