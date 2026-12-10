"""Shared domain services (grading, transcripts, access checks)."""
from flask import g

from .db import query


def letter_for(percent):
    if percent is None:
        return None
    row = query("SELECT letter, grade_points FROM grade_scale WHERE ? BETWEEN min_percent AND max_percent"
                " ORDER BY min_percent DESC LIMIT 1", (round(percent, 2),), one=True)
    return row["letter"] if row else None


def grade_points(letter):
    row = query("SELECT grade_points FROM grade_scale WHERE letter = ?", (letter,), one=True)
    return row["grade_points"] if row else None


def section_progress(student_id, section_id, released_only=True):
    """Weighted running percentage for a student in a section.

    Returns (percent_of_graded_weight, graded_weight, contribution)."""
    rows = query(
        "SELECT a.weight_percent, a.max_score, s.score FROM assessment a"
        " JOIN submission s ON s.assessment_id = a.id AND s.student_id = ?"
        " WHERE a.section_id = ? AND s.score IS NOT NULL" + (" AND a.grades_released = 1" if released_only else ""),
        (student_id, section_id))
    weight = sum(r["weight_percent"] for r in rows)
    contribution = sum(r["score"] / r["max_score"] * r["weight_percent"] for r in rows)
    pct = round(contribution / weight * 100, 2) if weight else None
    return pct, weight, round(contribution, 2)


def transcript(student_id):
    rows = query(
        "SELECT c.code, c.title, c.credits, t.name AS term, e.status, e.final_percent, e.letter_grade, e.section_id"
        " FROM enrollment e JOIN course_section s ON s.id = e.section_id JOIN course c ON c.id = s.course_id"
        " JOIN term t ON t.id = s.term_id WHERE e.student_id = ? AND e.status <> 'dropped'"
        " ORDER BY t.start_date, c.code", (student_id,))
    total_pts = total_cr = earned = 0
    lines = []
    for r in rows:
        line = dict(r)
        gp = grade_points(r["letter_grade"]) if r["letter_grade"] else None
        line["grade_points"] = gp
        if r["status"] == "completed" and gp is not None:
            total_pts += gp * r["credits"]
            total_cr += r["credits"]
            if r["letter_grade"] != "F":
                earned += r["credits"]
        lines.append(line)
    gpa = round(total_pts / total_cr, 2) if total_cr else None
    return lines, gpa, earned


def can_view_student(student_id):
    """Registrar/admin, the student, their verified guardians and the student's teachers."""
    from .auth import has_role

    if has_role("registrar"):
        return True
    if g.get("student") and g.student["id"] == student_id:
        return True
    if "parent" in g.roles and query("SELECT 1 FROM guardian_link WHERE parent_user_id=? AND student_id=? AND is_verified=1",
                                     (g.user["id"], student_id), one=True):
        return True
    if g.get("staff") and query(
            "SELECT 1 FROM enrollment e JOIN course_section s ON s.id = e.section_id"
            " LEFT JOIN section_ta st ON st.section_id = s.id"
            " WHERE e.student_id = ? AND (s.instructor_id = ? OR st.staff_id = ?)",
            (student_id, g.staff["id"], g.staff["id"]), one=True):
        return True
    return False


def teaches_section(section_id):
    """Instructor or TA of a section (or admin)."""
    from .auth import has_role

    if has_role():  # admin
        return True
    if not g.get("staff"):
        return False
    return bool(query("SELECT 1 FROM course_section s LEFT JOIN section_ta t ON t.section_id = s.id"
                      " WHERE s.id = ? AND (s.instructor_id = ? OR t.staff_id = ?)",
                      (section_id, g.staff["id"], g.staff["id"]), one=True))
