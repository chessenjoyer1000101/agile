import sqlite3

import pytest


def one(conn, sql, args=()):
    return conn.execute(sql, args).fetchone()[0]


def raises(conn, rule, sql, args=()):
    with pytest.raises(sqlite3.IntegrityError) as exc:
        conn.execute(sql, args)
    assert rule in str(exc.value) or rule == "CHECK" and "CHECK" in str(exc.value) or rule == "UNIQUE" and "UNIQUE" in str(exc.value), str(exc.value)


def test_br12_no_double_booking(conn):
    room = one(conn, "SELECT id FROM room WHERE code='M-MR1'")
    user = one(conn, "SELECT id FROM app_user WHERE username='admin'")
    purpose = one(conn, "SELECT id FROM lookup WHERE category='booking_purpose' AND code='meeting'")
    conn.execute("INSERT INTO booking(room_id, booked_by, title, purpose_id, start_at, end_at, attendees, status)"
                 " VALUES (?,?,?,?,'2030-01-01 10:00','2030-01-01 12:00',5,'approved')", (room, user, "A", purpose))
    raises(conn, "BR-12", "INSERT INTO booking(room_id, booked_by, title, purpose_id, start_at, end_at, attendees)"
                          " VALUES (?,?,?,?,'2030-01-01 11:00','2030-01-01 13:00',5)", (room, user, "B", purpose))
    # back-to-back is fine
    conn.execute("INSERT INTO booking(room_id, booked_by, title, purpose_id, start_at, end_at, attendees)"
                 " VALUES (?,?,?,?,'2030-01-01 12:00','2030-01-01 13:00',5)", (room, user, "C", purpose))


def test_br11_br13_br14_booking_rules(conn):
    room = one(conn, "SELECT id FROM room WHERE code='M-MR1'")  # capacity 12
    user = one(conn, "SELECT id FROM app_user WHERE username='admin'")
    purpose = one(conn, "SELECT id FROM lookup WHERE category='booking_purpose' AND code='meeting'")
    raises(conn, "CHECK", "INSERT INTO booking(room_id, booked_by, title, purpose_id, start_at, end_at) VALUES (?,?,?,?,'2030-01-02 12:00','2030-01-02 10:00')",
           (room, user, "x", purpose))
    raises(conn, "BR-13", "INSERT INTO booking(room_id, booked_by, title, purpose_id, start_at, end_at, attendees) VALUES (?,?,?,?,'2030-01-02 10:00','2030-01-02 11:00',50)",
           (room, user, "x", purpose))
    conn.execute("UPDATE room SET is_active = 0 WHERE id = ?", (room,))
    raises(conn, "BR-14", "INSERT INTO booking(room_id, booked_by, title, purpose_id, start_at, end_at) VALUES (?,?,?,?,'2030-01-03 10:00','2030-01-03 11:00')",
           (room, user, "x", purpose))


def test_br19_br20_resource_stock(conn):
    res = one(conn, "SELECT id FROM resource WHERE code='PROJ-EPS'")  # 6 units
    user = one(conn, "SELECT id FROM app_user WHERE username='facilities'")
    dept = one(conn, "SELECT id FROM department WHERE code='CS'")
    conn.execute("INSERT INTO resource_allocation(resource_id, target_type, department_id, quantity, allocated_by) VALUES (?,?,?,?,?)",
                 (res, "department", dept, 5, user))
    raises(conn, "BR-19", "INSERT INTO resource_allocation(resource_id, target_type, department_id, quantity, allocated_by) VALUES (?,?,?,?,?)",
           (res, "department", dept, 2, user))
    raises(conn, "BR-20", "UPDATE resource SET total_quantity = 3 WHERE id = ?", (res,))
    # BR-18: target must be consistent
    raises(conn, "CHECK", "INSERT INTO resource_allocation(resource_id, target_type, user_id, quantity, allocated_by) VALUES (?,?,?,?,?)",
           (res, "department", user, 1, user))


def test_br34_br36_enrollment_rules(conn):
    mona = one(conn, "SELECT s.id FROM student s JOIN app_user u ON u.id=s.user_id WHERE u.username='student.mona'")
    cs340 = one(conn, "SELECT s.id FROM course_section s JOIN course c ON c.id=s.course_id WHERE c.code='CS340'")
    raises(conn, "BR-36", "INSERT INTO enrollment(student_id, section_id) VALUES (?,?)", (mona, cs340))
    bus = one(conn, "SELECT s.id FROM course_section s JOIN course c ON c.id=s.course_id WHERE c.code='BUS101'")
    sara = one(conn, "SELECT s.id FROM student s JOIN app_user u ON u.id=s.user_id WHERE u.username='student.sara'")
    conn.execute("UPDATE student SET status='suspended' WHERE id = ?", (sara,))
    raises(conn, "BR-35", "INSERT INTO enrollment(student_id, section_id) VALUES (?,?)", (sara, bus))
    conn.execute("UPDATE student SET status='active' WHERE id = ?", (sara,))
    conn.execute("UPDATE course_section SET capacity = 1 WHERE id = ?", (bus,))  # Mona already holds the only seat
    raises(conn, "BR-34", "INSERT INTO enrollment(student_id, section_id) VALUES (?,?)", (sara, bus))
    conn.execute("UPDATE course_section SET capacity = 100 WHERE id = ?", (bus,))
    raises(conn, "UNIQUE", "INSERT INTO enrollment(student_id, section_id) VALUES (?,?)", (mona, bus))  # BR-33


def test_br38_br40_br41_assessment_rules(conn):
    sec = one(conn, "SELECT s.id FROM course_section s JOIN course c ON c.id=s.course_id WHERE c.code='CS305'")  # 70% used
    prof = one(conn, "SELECT id FROM app_user WHERE username='prof.smith'")
    raises(conn, "BR-38", "INSERT INTO assessment(section_id, title, kind, max_score, weight_percent, created_by) VALUES (?,?,?,?,?,?)",
           (sec, "Too heavy", "project", 100, 31, prof))
    conn.execute("INSERT INTO assessment(section_id, title, kind, max_score, weight_percent, created_by) VALUES (?,?,?,?,?,?)",
                 (sec, "Project", "project", 50, 30, prof))
    aid = one(conn, "SELECT id FROM assessment WHERE title='Project'")
    sara = one(conn, "SELECT s.id FROM student s JOIN app_user u ON u.id=s.user_id WHERE u.username='student.sara'")
    mona = one(conn, "SELECT s.id FROM student s JOIN app_user u ON u.id=s.user_id WHERE u.username='student.mona'")
    raises(conn, "BR-40", "INSERT INTO submission(assessment_id, student_id, score) VALUES (?,?,60)", (aid, sara))
    raises(conn, "BR-41", "INSERT INTO submission(assessment_id, student_id) VALUES (?,?)", (aid, mona))


def test_staff_rules(conn):
    smith = one(conn, "SELECT s.id FROM staff s JOIN app_user u ON u.id=s.user_id WHERE u.username='prof.smith'")
    smith_user = one(conn, "SELECT id FROM app_user WHERE username='prof.smith'")
    hr = one(conn, "SELECT id FROM app_user WHERE username='hr.hana'")
    annual = one(conn, "SELECT id FROM leave_type WHERE code='annual'")  # 21 days
    raises(conn, "BR-53", "INSERT INTO performance_review(staff_id, reviewer_id, period, teaching_score, research_score, service_score) VALUES (?,?,'2099',3,3,3)",
           (smith, smith_user))
    raises(conn, "CHECK", "INSERT INTO performance_review(staff_id, reviewer_id, period, teaching_score, research_score, service_score) VALUES (?,?,'2099',6,3,3)",
           (smith, hr))
    conn.execute("INSERT INTO leave_request(staff_id, leave_type_id, start_date, end_date) VALUES (?,?,'2031-03-01','2031-03-15')", (smith, annual))
    raises(conn, "BR-57", "INSERT INTO leave_request(staff_id, leave_type_id, start_date, end_date) VALUES (?,?,'2031-03-10','2031-03-12')", (smith, annual))
    conn.execute("UPDATE leave_request SET status='approved' WHERE staff_id=? AND start_date='2031-03-01'", (smith,))
    conn.execute("INSERT INTO leave_request(staff_id, leave_type_id, start_date, end_date) VALUES (?,?,'2031-06-01','2031-06-10')", (smith, annual))
    raises(conn, "BR-58", "UPDATE leave_request SET status='approved' WHERE staff_id=? AND start_date='2031-06-01'", (smith,))
    # generated columns
    assert one(conn, "SELECT days FROM leave_request WHERE staff_id=? AND start_date='2031-03-01'", (smith,)) == 15
    assert one(conn, "SELECT net FROM payroll_record LIMIT 1") > 0
    raises(conn, "UNIQUE", "INSERT INTO payroll_record(staff_id, period, gross) SELECT staff_id, period, 1 FROM payroll_record LIMIT 1")


def test_community_rules(conn):
    parent = one(conn, "SELECT id FROM app_user WHERE username='parent.ahmed'")
    youssef = one(conn, "SELECT s.id FROM student s JOIN app_user u ON u.id=s.user_id WHERE u.username='student.youssef'")
    raises(conn, "BR-62", "INSERT INTO conversation(subject, kind, student_id, created_by) VALUES ('x','parent_teacher',?,?)", (youssef, parent))
    conv = one(conn, "SELECT id FROM conversation LIMIT 1")
    outsider = one(conn, "SELECT id FROM app_user WHERE username='student.mona'")
    raises(conn, "BR-61", "INSERT INTO message(conversation_id, sender_id, body) VALUES (?,?,'hi')", (conv, outsider))
    ev = one(conn, "SELECT id FROM event WHERE title='Orientation Day'")
    conn.execute("UPDATE event SET capacity = 1 WHERE id = ?", (ev,))
    conn.execute("INSERT INTO event_rsvp(event_id, user_id) VALUES (?,?)", (ev, parent))
    raises(conn, "BR-66", "INSERT INTO event_rsvp(event_id, user_id) VALUES (?,?)", (ev, outsider))


def test_lookup_driven_types_can_grow_without_ddl(conn):
    before = one(conn, "SELECT COUNT(*) FROM sqlite_master")
    conn.execute("INSERT INTO lookup(category, code, label) VALUES ('room_type','vr_lab','VR Laboratory')")
    building = one(conn, "SELECT id FROM building LIMIT 1")
    vr = one(conn, "SELECT id FROM lookup WHERE code='vr_lab'")
    conn.execute("INSERT INTO room(building_id, code, name, room_type_id, capacity) VALUES (?,?,?,?,?)", (building, "VR-1", "VR Lab", vr, 10))
    assert one(conn, "SELECT COUNT(*) FROM sqlite_master") == before


def test_migrations_are_idempotent(conn):
    from app.db import migrate

    assert migrate(conn) == []
    assert one(conn, "SELECT COUNT(*) FROM schema_migration") == 7


@pytest.mark.parametrize("rule, kind, sql", [
    ("BR-10", "CHECK", "UPDATE room SET capacity = 0 WHERE code = 'M-101'"),
    ("BR-17", "UNIQUE", "INSERT INTO admission_application(applicant_name, email, program_id)"
                        " SELECT applicant_name, email, program_id FROM admission_application"
                        " WHERE status IN ('submitted', 'under_review') LIMIT 1"),
    ("BR-30", "UNIQUE", "INSERT INTO term(code, name, start_date, end_date, is_current)"
                        " VALUES ('T-NEXT', 'Next term', '2027-02-01', '2027-06-01', 1)"),
    ("BR-31", "CHECK", "UPDATE course SET credits = 13 WHERE code = 'CS101'"),
    ("BR-31", "UNIQUE", "UPDATE course SET code = 'CS201' WHERE code = 'CS101'"),
    ("BR-32", "CHECK", "INSERT INTO course_prerequisite SELECT id, id FROM course WHERE code = 'CS101'"),
    ("BR-37", "CHECK", "UPDATE learning_content SET url = NULL, body = NULL"),
    ("BR-50", "CHECK", "UPDATE office_hour SET day_of_week = 7"),
    ("BR-50", "CHECK", "UPDATE office_hour SET end_time = start_time"),
    ("BR-52", "UNIQUE", "INSERT INTO performance_review(staff_id, reviewer_id, period, teaching_score, research_score, service_score)"
                        " SELECT staff_id, reviewer_id, period, 3, 3, 3 FROM performance_review LIMIT 1"),
    ("BR-60", "CHECK", "UPDATE conversation SET student_id = NULL WHERE kind = 'parent_teacher'"),
    ("BR-64", "CHECK", "UPDATE announcement SET expires_at = datetime(publish_at, '-1 day')"),
    ("BR-65", "CHECK", "UPDATE event SET end_at = datetime(start_at, '-1 hour') WHERE end_at IS NOT NULL"),
])
def test_declarative_rules(conn, rule, kind, sql):
    raises(conn, kind, sql)


def test_br02_soft_deleted_user_is_inactive(conn):
    conn.execute("UPDATE app_user SET deleted_at = datetime('now') WHERE username = 'ta.omar'")
    assert one(conn, "SELECT is_active FROM app_user WHERE username = 'ta.omar'") == 0
