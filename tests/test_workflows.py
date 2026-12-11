"""End-to-end user stories through the web UI (one test per backlog feature)."""
from datetime import datetime, timedelta


def future(days, hour):
    return (datetime.now() + timedelta(days=days)).replace(hour=hour, minute=0).strftime("%Y-%m-%dT%H:%M")


def q(conn, sql, args=()):
    return conn.execute(sql, args).fetchone()


# ---------------------------------------------------------------- Facilities
def test_room_booking_flow(as_user, conn):
    c = as_user("student.mona")
    room = q(conn, "SELECT id FROM room WHERE code='M-MR1'")[0]
    purpose = q(conn, "SELECT id FROM lookup WHERE category='booking_purpose' AND code='meeting'")[0]
    data = {"room_id": room, "title": "Study group", "purpose_id": purpose, "attendees": 5,
            "start_at": future(30, 10), "end_at": future(30, 11), "repeat_weeks": 3}
    r = c.post("/facilities/bookings/new", data=data, follow_redirects=True)
    assert b"3 occurrences" in r.data
    r = c.post("/facilities/bookings/new", data={**data, "repeat_weeks": 1}, follow_redirects=True)
    assert b"BR-12" in r.data  # double booking rejected with a friendly message
    c = as_user("facilities")
    bid = q(conn, "SELECT id FROM booking WHERE title='Study group' ORDER BY id LIMIT 1")[0]
    c.post(f"/facilities/bookings/{bid}/status", data={"status": "approved"})
    assert q(conn, "SELECT status FROM booking WHERE id=?", (bid,))[0] == "approved"
    # availability search excludes the booked room
    r = c.get("/facilities/rooms", query_string={"free_from": future(30, 10), "free_to": future(30, 11)})
    assert b"M-MR1" not in r.data and b"M-101" in r.data


def test_room_usage_report(as_user, conn):
    c = as_user("facilities")
    room = q(conn, "SELECT id FROM room WHERE code='M-201'")[0]
    purpose = q(conn, "SELECT id FROM lookup WHERE category='booking_purpose' AND code='meeting'")[0]
    c.post("/facilities/bookings/new", data={"room_id": room, "title": "Usage check", "purpose_id": purpose,
           "attendees": 100, "start_at": future(3, 9), "end_at": future(3, 12), "repeat_weeks": 1})
    conn.execute("UPDATE booking SET status='approved' WHERE title='Usage check'")
    conn.commit()
    r = c.get("/facilities/usage")
    assert r.status_code == 200 and b"M-201" in r.data and b"Hours by purpose" in r.data
    assert as_user("student.sara").get("/facilities/usage").status_code == 403


def test_maintenance_flow(as_user, conn):
    c = as_user("prof.nour")
    room = q(conn, "SELECT id FROM room WHERE code='M-101'")[0]
    c.post("/facilities/maintenance", data={"room_id": room, "title": "Broken chair", "priority": "low"})
    c = as_user("facilities")
    mid = q(conn, "SELECT id FROM maintenance_request WHERE title='Broken chair'")[0]
    c.post(f"/facilities/maintenance/{mid}", data={"status": "resolved", "assigned_to": ""})
    row = q(conn, "SELECT status, resolved_at FROM maintenance_request WHERE id=?", (mid,))
    assert row[0] == "resolved" and row[1]


def test_admission_to_student_flow(client, as_user, conn):
    prog = q(conn, "SELECT id FROM program WHERE code='MBBCH'")[0]
    r = client.post("/facilities/admissions/apply", data={"applicant_name": "Test Applicant", "email": "applicant@test.example.com",
                                                         "program_id": prog, "previous_gpa": "3.7", "eav__entrance_exam_score": "88"})
    assert b"Application received" in r.data
    app_id = q(conn, "SELECT id FROM admission_application WHERE email='applicant@test.example.com'")[0]
    c = as_user("registrar")
    c.post(f"/facilities/admissions/{app_id}", data={"action": "decision", "status": "accepted", "decision_notes": "Welcome"})
    st = q(conn, "SELECT student_id FROM admission_application WHERE id=?", (app_id,))[0]
    assert st is not None
    assert q(conn, "SELECT u.username FROM student s JOIN app_user u ON u.id=s.user_id WHERE s.id=?", (st,))[0] == "applicant"
    r = c.get(f"/facilities/students/{st}/transcript")
    assert b"Official Academic Transcript" in r.data


def test_transcript_request_flow(as_user, conn):
    c = as_user("student.sara")
    c.post("/facilities/transcript-requests", data={"purpose": "Scholarship"})
    c = as_user("registrar")
    rid = q(conn, "SELECT id FROM transcript_request WHERE purpose='Scholarship'")[0]
    c.post(f"/facilities/transcript-requests/{rid}", data={"status": "issued"})
    assert q(conn, "SELECT status FROM transcript_request WHERE id=?", (rid,))[0] == "issued"


def test_resource_allocation_flow(as_user, conn):
    c = as_user("facilities")
    res = q(conn, "SELECT id FROM resource WHERE code='LIC-ADOBE'")[0]  # 25 seats
    sara = q(conn, "SELECT id FROM app_user WHERE username='student.sara'")[0]
    c.post(f"/facilities/resources/{res}", data={"target_type": "student", "user_id": sara, "quantity": 1})
    r = c.post(f"/facilities/resources/{res}", data={"target_type": "department", "department_id": 1, "quantity": 30}, follow_redirects=True)
    assert b"BR-19" in r.data
    r = as_user("student.sara").get("/facilities/resources")
    assert b"Adobe Creative Cloud" in r.data and b"Allocated to me" in r.data


def test_student_records_permissions(as_user):
    assert as_user("student.sara").get("/facilities/students").status_code == 403
    assert as_user("student.sara").get("/facilities/students/2").status_code == 403  # Youssef's record
    assert as_user("parent.ahmed").get("/facilities/students/1").status_code == 200  # verified child
    assert as_user("parent.ahmed").get("/facilities/students/2").status_code == 403


# ---------------------------------------------------------------- Curriculum
def test_core_elective_selection(as_user, conn):
    c = as_user("student.sara")
    r = c.get("/curriculum/my-program")
    assert b"Core subjects" in r.data and b"CS340" in r.data
    cs340 = q(conn, "SELECT s.id FROM course_section s JOIN course c ON c.id=s.course_id WHERE c.code='CS340'")[0]
    r = c.post(f"/curriculum/sections/{cs340}/enroll", follow_redirects=True)
    assert b"BR-36" in r.data  # prerequisite missing
    r = c.get(f"/curriculum/sections/{cs340}")
    assert b"Enrol to access course content" in r.data


def test_course_catalogue_management(as_user, conn):
    c = as_user("registrar")
    cs = q(conn, "SELECT id FROM department WHERE code='CS'")[0]
    progs = {r[0]: r[1] for r in conn.execute("SELECT code, id FROM program")}
    lang = q(conn, "SELECT o.id FROM eav_attribute_option o JOIN eav_attribute a ON a.id=o.attribute_id WHERE a.code='language' AND o.code='ar'")[0]
    c.post("/curriculum/courses/new", data={"code": "cs410", "title": "Cloud Computing", "credits": 3, "department_id": cs, "is_active": "1",
                                            f"kind_{progs['BSC-CS']}": "elective", f"kind_{progs['BBA']}": "core", "eav__language": lang})
    cid = q(conn, "SELECT id FROM course WHERE code='CS410'")[0]
    kinds = dict(conn.execute("SELECT p.code, pc.course_kind FROM program_course pc JOIN program p ON p.id=pc.program_id WHERE course_id=?", (cid,)).fetchall())
    assert kinds == {"BSC-CS": "elective", "BBA": "core"}
    assert b"Arabic" in c.get(f"/curriculum/courses/{cid}").data


def test_lms_and_content(as_user, conn):
    c = as_user("prof.smith")
    sec = q(conn, "SELECT s.id FROM course_section s JOIN course c ON c.id=s.course_id WHERE c.code='CS305'")[0]
    c.post(f"/curriculum/sections/{sec}/content", data={"title": "Sprint planning video", "content_type": "video", "url": "https://v.example.com/1"})
    c.post(f"/curriculum/sections/{sec}/lms", data={"action": "sync"})
    feed = c.get(f"/api/lms/sections/{sec}/export").get_json()
    assert any(x["title"] == "Sprint planning video" for x in feed["content"]) and feed["roster"]
    assert as_user("student.mona").get(f"/api/lms/sections/{sec}/export").status_code == 403


def test_assessment_quiz_grading_flow(as_user, conn):
    sec = q(conn, "SELECT s.id FROM course_section s JOIN course c ON c.id=s.course_id WHERE c.code='CS305'")[0]
    quiz = q(conn, "SELECT id FROM assessment WHERE kind='quiz' AND section_id=?", (sec,))[0]
    correct = [r[0] for r in conn.execute("SELECT o.id FROM quiz_option o JOIN quiz_question q ON q.id=o.question_id"
                                          " WHERE q.assessment_id=? AND o.is_correct=1 ORDER BY q.id", (quiz,))]
    qids = [r[0] for r in conn.execute("SELECT id FROM quiz_question WHERE assessment_id=? ORDER BY id", (quiz,))]
    c = as_user("student.youssef")
    answers = {f"q{qid}": opt for qid, opt in zip(qids, correct)}
    answers[f"q{qids[0]}"] = correct[0] + 1  # one wrong answer
    c.post(f"/curriculum/assessments/{quiz}", data=answers)
    sid = q(conn, "SELECT s.id FROM student s JOIN app_user u ON u.id=s.user_id WHERE u.username='student.youssef'")[0]
    assert q(conn, "SELECT score FROM submission WHERE assessment_id=? AND student_id=?", (quiz, sid))[0] == 2.0
    # grades are hidden until released
    assert b"not released" in c.get("/curriculum/grades").data
    p = as_user("prof.smith")
    p.post(f"/curriculum/assessments/{quiz}/flags", data={"field": "grades_released", "value": "1"})
    # professor creates the remaining 30% and finalises
    p.post(f"/curriculum/sections/{sec}/assessments/new", data={"title": "Project", "kind": "project", "max_score": 100, "weight_percent": 30, "is_published": "1"})
    final = q(conn, "SELECT id FROM assessment WHERE section_id=? AND kind='final'", (sec,))[0]
    p.post(f"/curriculum/assessments/{final}/grade", data={"student_id": sid, "score": 120, "feedback": "x"}, follow_redirects=True)
    assert q(conn, "SELECT COUNT(*) FROM submission WHERE assessment_id=? AND student_id=?", (final, sid))[0] == 0  # BR-40
    p.post(f"/curriculum/assessments/{final}/grade", data={"student_id": sid, "score": 80, "feedback": "Good"})
    p.post(f"/curriculum/sections/{sec}/finalize")
    row = q(conn, "SELECT status, final_percent, letter_grade FROM enrollment WHERE student_id=? AND section_id=?", (sid, sec))
    assert row[0] == "completed" and row[2] is not None
    r = as_user("student.youssef").get("/curriculum/grades")
    assert b"final" in r.data


def test_grades_are_private(as_user):
    assert as_user("student.youssef").get("/curriculum/grades?student_id=1").status_code == 403
    assert as_user("parent.ahmed").get("/curriculum/grades?student_id=1").status_code == 200


# ---------------------------------------------------------------- Staff
def test_directory_and_office_hours(as_user, conn):
    c = as_user("student.sara")
    r = c.get("/staff/directory")
    assert b"Dr. John Smith" in r.data and b"Office hours" in r.data and b"CS305" in r.data
    smith = q(conn, "SELECT s.id FROM staff s JOIN app_user u ON u.id=s.user_id WHERE u.username='prof.smith'")[0]
    assert c.post(f"/staff/{smith}/office-hours", data={"day_of_week": 4, "start_time": "09:00", "end_time": "10:00"}).status_code == 403
    p = as_user("prof.smith")
    p.post(f"/staff/{smith}/office-hours", data={"day_of_week": 4, "start_time": "09:00", "end_time": "10:00", "location": "SCI-305"})
    assert q(conn, "SELECT COUNT(*) FROM office_hour WHERE staff_id=?", (smith,))[0] == 3


def test_ta_duties(as_user, conn):
    p = as_user("prof.smith")
    sec = q(conn, "SELECT s.id FROM course_section s JOIN course c ON c.id=s.course_id WHERE c.code='CS305'")[0]
    ta = q(conn, "SELECT s.id FROM staff s JOIN app_user u ON u.id=s.user_id WHERE u.username='ta.omar'")[0]
    p.post("/staff/ta", data={"section_id": sec, "ta_staff_id": ta, "title": "Proctor quiz 2", "hours": 2})
    duty = q(conn, "SELECT id FROM ta_duty WHERE title='Proctor quiz 2'")[0]
    as_user("ta.omar").post("/staff/ta", data={"duty_id": duty, "status": "done"})
    assert q(conn, "SELECT status FROM ta_duty WHERE id=?", (duty,))[0] == "done"


def test_performance_research_development(as_user, conn):
    hr = as_user("hr.hana")
    nour = q(conn, "SELECT s.id FROM staff s JOIN app_user u ON u.id=s.user_id WHERE u.username='prof.nour'")[0]
    hr.post("/staff/performance", data={"staff_id": nour, "period": "2026", "teaching_score": 4, "research_score": 5, "service_score": 3})
    assert q(conn, "SELECT overall_score FROM performance_review WHERE staff_id=? AND period='2026'", (nour,))[0] == 4.0
    p = as_user("prof.nour")
    pt = q(conn, "SELECT id FROM lookup WHERE category='publication_type' AND code='journal'")[0]
    p.post("/staff/research", data={"title": "Agile at Scale", "pub_type_id": pt, "year": 2026, "is_public": "1"})
    p.post("/staff/development", data={"title": "Advanced Scrum", "start_date": "2026-11-01", "hours": 8})
    assert b"Agile at Scale" in as_user("student.sara").get("/staff/research").data
    assert b"Advanced Scrum" in as_user("hr.hana").get("/staff/development").data


def test_payroll_leave_benefits(as_user, conn):
    hr = as_user("hr.hana")
    from io import BytesIO
    csv_data = b"employee_number,period,gross,allowances,deductions,paid_on\nEMP0001,2026-12,43000,4000,6000,2026-12-28\nBAD,2026-12,1,0,0,\n"
    r = hr.post("/staff/payroll", data={"csv_file": (BytesIO(csv_data), "payroll.csv")}, content_type="multipart/form-data", follow_redirects=True)
    assert b"Imported 1 payroll record" in r.data and b"unknown employee" in r.data
    assert q(conn, "SELECT net FROM payroll_record WHERE period='2026-12' AND staff_id=(SELECT id FROM staff WHERE employee_number='EMP0001')")[0] == 41000
    p = as_user("prof.smith")
    assert b"41000.00" in p.get("/staff/payroll").data
    other = q(conn, "SELECT id FROM payroll_record WHERE staff_id=(SELECT id FROM staff WHERE employee_number='EMP0002') LIMIT 1")[0]
    assert p.get(f"/staff/payroll/{other}").status_code == 403  # cannot see colleague's payslip
    annual = q(conn, "SELECT id FROM leave_type WHERE code='annual'")[0]
    p.post("/staff/leave", data={"leave_type_id": annual, "start_date": "2027-02-01", "end_date": "2027-02-05", "reason": "Conference"})
    lid = q(conn, "SELECT id FROM leave_request WHERE reason='Conference'")[0]
    assert p.post("/staff/leave", data={"leave_id": lid, "status": "approved"}).status_code == 403  # no self-approval
    as_user("hr.hana").post("/staff/leave", data={"leave_id": lid, "status": "approved"})
    assert q(conn, "SELECT status, days FROM leave_request WHERE id=?", (lid,))[0:2] == ("approved", 5)
    gym = q(conn, "SELECT id FROM benefit WHERE code='gym'")[0]
    as_user("prof.smith").post("/staff/benefits", data={"benefit_id": gym, "coverage_level": "individual"})
    assert q(conn, "SELECT COUNT(*) FROM staff_benefit WHERE benefit_id=?", (gym,))[0] == 1


# ---------------------------------------------------------------- Community
def test_parent_teacher_communication(as_user, conn):
    c = as_user("parent.ahmed")
    r = c.get("/community/parent")
    assert b"Sara Ahmed" in r.data and b"CS305" in r.data
    smith = q(conn, "SELECT id FROM app_user WHERE username='prof.smith'")[0]
    nour = q(conn, "SELECT id FROM app_user WHERE username='prof.nour'")[0]
    sara = q(conn, "SELECT s.id FROM student s JOIN app_user u ON u.id=s.user_id WHERE u.username='student.sara'")[0]
    r = c.post("/community/messages", data={"to_user": smith, "student_id": sara, "subject": "Homework", "body": "Question"}, follow_redirects=True)
    assert b"Homework" in r.data
    assert c.post("/community/messages", data={"to_user": nour, "subject": "x", "body": "y"}).status_code == 403  # not Sara's teacher
    conv = q(conn, "SELECT id FROM conversation WHERE subject='Homework'")[0]
    assert as_user("student.mona").get(f"/community/messages/{conv}").status_code == 403  # secure
    p = as_user("prof.smith")
    p.post(f"/community/messages/{conv}", data={"body": "Answer"})
    assert q(conn, "SELECT COUNT(*) FROM message WHERE conversation_id=?", (conv,))[0] == 2


def test_student_staff_meeting_and_forum(as_user, conn):
    s = as_user("student.mona")
    nour = q(conn, "SELECT id FROM app_user WHERE username='prof.nour'")[0]
    s.post("/community/meetings", data={"staff_user_id": nour, "topic": "Career advice", "requested_start": future(5, 11), "duration_minutes": 30})
    mid = q(conn, "SELECT id FROM meeting_request WHERE topic='Career advice'")[0]
    assert s.post("/community/meetings", data={"meeting_id": mid, "status": "confirmed"}).status_code == 403
    as_user("prof.nour").post("/community/meetings", data={"meeting_id": mid, "status": "confirmed", "response_note": "See you"})
    assert q(conn, "SELECT status FROM meeting_request WHERE id=?", (mid,))[0] == "confirmed"
    s = as_user("student.mona")
    s.post("/community/forum", data={"title": "Elective advice", "body": "Which elective?"})
    tid = q(conn, "SELECT id FROM forum_thread WHERE title='Elective advice'")[0]
    as_user("prof.nour").post(f"/community/forum/{tid}", data={"body": "Take CS340"})
    post = q(conn, "SELECT id FROM forum_post WHERE body='Take CS340'")[0]
    as_user("prof.nour").post(f"/community/forum/{tid}", data={"answer": post})
    assert q(conn, "SELECT is_resolved FROM forum_thread WHERE id=?", (tid,))[0] == 1


def test_targeted_announcements_and_events(as_user, conn):
    r = as_user("registrar")
    r.post("/community/announcements", data={"title": "Staff meeting", "body": "Faculty only", "audience_role": "professor", "priority": "urgent"})
    assert b"Staff meeting" in as_user("prof.smith").get("/").data
    assert b"Staff meeting" not in as_user("student.sara").get("/").data
    assert b"Parents&#39; evening" in as_user("parent.ahmed").get("/community/announcements").data
    assert q(conn, "SELECT COUNT(*) FROM notification WHERE title='URGENT: Staff meeting'")[0] == 2
    cat = q(conn, "SELECT id FROM lookup WHERE category='event_category' AND code='career'")[0]
    r = as_user("registrar")
    r.post("/community/events", data={"title": "Hackathon", "category_id": cat, "start_at": future(20, 9), "capacity": 1,
                                      "eav__meeting_link": "https://meet.example.com/hack"})
    eid = q(conn, "SELECT id FROM event WHERE title='Hackathon'")[0]
    as_user("student.sara").post(f"/community/events/{eid}/rsvp", data={"status": "going"})
    resp = as_user("student.mona").post(f"/community/events/{eid}/rsvp", data={"status": "going"}, follow_redirects=True)
    assert b"BR-66" in resp.data
    assert b"meet.example.com/hack" in as_user("student.mona").get("/community/events").data


def test_role_based_access(as_user):
    student = as_user("student.sara")
    for url in ["/admin/users", "/admin/eav", "/facilities/admissions", "/staff/ta", "/community/guardians"]:
        assert student.get(url).status_code == 403, url
    assert as_user("admin").get("/admin/schema").status_code == 200
