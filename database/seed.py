"""Demo data for the University Management System.

Run through `flask --app run init-db` (applies migrations first).
All demo accounts use the password:  password
"""
from datetime import date, datetime, timedelta

from werkzeug.security import generate_password_hash

ROLES = [
    ("admin", "System Administrator", "Full access, manages EAV attributes, lookups and users"),
    ("registrar", "Registrar / Admin Office", "Student records, admissions, transcripts, catalogue"),
    ("facilities", "Facilities Manager", "Rooms, bookings approval, maintenance, resources"),
    ("hr", "Human Resources", "Payroll, leave approval, benefits, performance reviews"),
    ("professor", "Professor / Lecturer", "Teaches sections, creates assessments, grades"),
    ("ta", "Teaching Assistant", "Assists sections, grades, manages TA duties"),
    ("student", "Student", "Enrols, submits work, views grades"),
    ("parent", "Parent / Guardian", "Follows child progress, talks to teachers"),
]

USERS = [
    # username, full name, roles
    ("admin", "Alice Admin", ["admin"]),
    ("registrar", "Rami Registrar", ["registrar"]),
    ("facilities", "Farah Facilities", ["facilities"]),
    ("hr.hana", "Hana HR", ["hr"]),
    ("prof.smith", "Dr. John Smith", ["professor"]),
    ("prof.nour", "Dr. Nour Hassan", ["professor"]),
    ("ta.omar", "Omar Tarek", ["ta"]),
    ("student.sara", "Sara Ahmed", ["student"]),
    ("student.youssef", "Youssef Ali", ["student"]),
    ("student.mona", "Mona Kamal", ["student"]),
    ("parent.ahmed", "Ahmed Mahmoud", ["parent"]),
]


def _id(conn, sql, args=()):
    row = conn.execute(sql, args).fetchone()
    return row[0] if row else None


def seed(conn):
    if _id(conn, "SELECT COUNT(*) FROM app_user"):
        return  # already seeded
    today = date.today()
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    pw = generate_password_hash("password")
    c = conn.cursor()

    for code, name, desc in ROLES:
        c.execute("INSERT INTO role(code, name, description) VALUES (?,?,?)", (code, name, desc))
    for code, name in [("CS", "Computer Science"), ("BUS", "Business Administration"),
                       ("MED", "Medicine"), ("ENG", "Engineering")]:
        c.execute("INSERT INTO department(code, name) VALUES (?,?)", (code, name))
    dept = {r[0]: r[1] for r in c.execute("SELECT code, id FROM department")}
    role = {r[0]: r[1] for r in c.execute("SELECT code, id FROM role")}

    uid = {}
    for username, full, roles in USERS:
        c.execute("INSERT INTO app_user(username, password_hash, full_name, email, phone) VALUES (?,?,?,?,?)",
                  (username, pw, full, f"{username}@uni.example.edu", "+20 100 000 0000"))
        uid[username] = c.lastrowid
        for r in roles:
            c.execute("INSERT INTO user_role(user_id, role_id) VALUES (?,?)", (uid[username], role[r]))

    lk = lambda cat, code: _id(conn, "SELECT id FROM lookup WHERE category=? AND code=?", (cat, code))

    # ---------------- Facilities ----------------
    c.execute("INSERT INTO building(code, name, address) VALUES ('MAIN','Main Building','Campus North'),"
              " ('SCI','Science Complex','Campus East')")
    b_main = _id(conn, "SELECT id FROM building WHERE code='MAIN'")
    b_sci = _id(conn, "SELECT id FROM building WHERE code='SCI'")
    rooms = [
        (b_main, "M-101", "Lecture Room 101", "classroom", 40, "CS"),
        (b_main, "M-201", "Grand Lecture Hall", "lecture_hall", 200, None),
        (b_sci, "S-LAB1", "Computer Lab 1", "lab", 30, "CS"),
        (b_sci, "S-LAB2", "Anatomy Lab", "lab", 25, "MED"),
        (b_main, "M-MR1", "Board Meeting Room", "meeting_room", 12, None),
    ]
    for b, code, name, rtype, cap, d in rooms:
        c.execute("INSERT INTO room(building_id, code, name, room_type_id, capacity, department_id) VALUES (?,?,?,?,?,?)",
                  (b, code, name, lk("room_type", rtype), cap, dept.get(d)))
    room = {r[0]: r[1] for r in c.execute("SELECT code, id FROM room")}

    def attr(type_code, code):
        return _id(conn, "SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id=a.entity_type_id"
                         " WHERE t.code=? AND a.code=?", (type_code, code))

    for rc, smart, acc in [("M-101", 1, 1), ("M-201", 1, 1), ("S-LAB1", 1, 0), ("S-LAB2", 0, 1)]:
        c.execute("INSERT INTO eav_value_int(attribute_id, entity_id, value) VALUES (?,?,?)",
                  (attr("room", "has_smart_board"), room[rc], smart))
        c.execute("INSERT INTO eav_value_int(attribute_id, entity_id, value) VALUES (?,?,?)",
                  (attr("room", "wheelchair_accessible"), room[rc], acc))
    c.execute("INSERT INTO eav_value_int(attribute_id, entity_id, value) VALUES (?,?,30)",
              (attr("room", "computer_count"), room["S-LAB1"]))

    def slot(days, hour, length=2):
        start = (now + timedelta(days=days)).replace(hour=hour)
        return start.strftime("%Y-%m-%d %H:%M"), (start + timedelta(hours=length)).strftime("%Y-%m-%d %H:%M")

    for rc, user, title, purpose, d, h, att, status in [
        ("M-201", "registrar", "Orientation Day", "event", 3, 10, 150, "approved"),
        ("S-LAB1", "prof.smith", "Extra lab session - CS101", "class", 1, 14, 25, "approved"),
        ("M-MR1", "prof.nour", "Curriculum committee", "meeting", 2, 9, 8, "pending"),
    ]:
        s, e = slot(d, h)
        c.execute("INSERT INTO booking(room_id, booked_by, title, purpose_id, start_at, end_at, attendees, status)"
                  " VALUES (?,?,?,?,?,?,?,?)", (room[rc], uid[user], title, lk("booking_purpose", purpose), s, e, att, status))
    c.execute("INSERT INTO maintenance_request(room_id, reported_by, title, description, priority) VALUES (?,?,?,?,?)",
              (room["S-LAB1"], uid["prof.smith"], "Projector flickering", "The projector in Lab 1 flickers constantly.", "high"))

    # Programs & students
    for code, name, d, lvl, cr in [("BSC-CS", "BSc Computer Science", "CS", "bachelor", 132),
                                   ("BBA", "Bachelor of Business Administration", "BUS", "bachelor", 128),
                                   ("MBBCH", "Bachelor of Medicine", "MED", "bachelor", 210)]:
        c.execute("INSERT INTO program(code, name, department_id, degree_level, total_credits_required) VALUES (?,?,?,?,?)",
                  (code, name, dept[d], lvl, cr))
    prog = {r[0]: r[1] for r in c.execute("SELECT code, id FROM program")}
    stu = {}
    for i, (u, p, dob) in enumerate([("student.sara", "BSC-CS", "2005-03-14"), ("student.youssef", "BSC-CS", "2004-11-02"),
                                     ("student.mona", "BBA", "2005-07-21")], start=1):
        c.execute("INSERT INTO student(user_id, student_number, program_id, enrollment_year, date_of_birth) VALUES (?,?,?,?,?)",
                  (uid[u], f"2024{i:04d}", prog[p], 2024, dob))
        stu[u] = c.lastrowid
    c.execute("INSERT INTO eav_value_int(attribute_id, entity_id, value) VALUES (?,?,1)", (attr("student", "scholarship"), stu["student.sara"]))
    c.execute("INSERT INTO eav_value_varchar(attribute_id, entity_id, value) VALUES (?,?,?)",
              (attr("student", "emergency_contact"), stu["student.sara"], "Ahmed Mahmoud +20 100 111 2222"))

    for name, email, p, gpa, st in [("Laila Samir", "laila@mail.example.com", "BSC-CS", 3.6, "submitted"),
                                    ("Karim Fathy", "karim@mail.example.com", "MBBCH", 3.9, "under_review"),
                                    ("Nadia Ezz", "nadia@mail.example.com", "BBA", 2.8, "waitlisted")]:
        c.execute("INSERT INTO admission_application(applicant_name, email, program_id, previous_gpa, status, statement)"
                  " VALUES (?,?,?,?,?,?)", (name, email, prog[p], gpa, st, "I am passionate about this field."))
    karim = _id(conn, "SELECT id FROM admission_application WHERE applicant_name='Karim Fathy'")
    c.execute("INSERT INTO eav_value_decimal(attribute_id, entity_id, value) VALUES (?,?,92.5)", (attr("admission", "entrance_exam_score"), karim))

    for code, name, rtype, qty, d in [("LAP-DELL", "Dell Latitude laptops", "equipment", 20, "CS"),
                                      ("PROJ-EPS", "Epson portable projector", "equipment", 6, None),
                                      ("LIC-MATLAB", "MATLAB campus licence seats", "software_license", 100, "ENG"),
                                      ("LIC-ADOBE", "Adobe Creative Cloud seats", "software_license", 25, None)]:
        c.execute("INSERT INTO resource(code, name, resource_type_id, total_quantity, owner_department_id) VALUES (?,?,?,?,?)",
                  (code, name, lk("resource_type", rtype), qty, dept.get(d)))
    res = {r[0]: r[1] for r in c.execute("SELECT code, id FROM resource")}
    c.execute("INSERT INTO eav_value_varchar(attribute_id, entity_id, value) VALUES (?,?,?)", (attr("resource", "license_key"), res["LIC-MATLAB"], "MLB-2026-CAMPUS-7781"))
    c.execute("INSERT INTO eav_value_datetime(attribute_id, entity_id, value) VALUES (?,?,?)", (attr("resource", "license_expiry"), res["LIC-MATLAB"], f"{today.year + 1}-08-31"))
    c.execute("INSERT INTO resource_allocation(resource_id, target_type, department_id, quantity, allocated_by, notes) VALUES (?,?,?,?,?,?)",
              (res["LIC-MATLAB"], "department", dept["ENG"], 60, uid["facilities"], "Engineering labs"))
    c.execute("INSERT INTO resource_allocation(resource_id, target_type, user_id, quantity, allocated_by, due_back) VALUES (?,?,?,?,?,?)",
              (res["LAP-DELL"], "staff", uid["prof.smith"], 1, uid["facilities"], (today + timedelta(days=120)).isoformat()))

    # ---------------- Staff (base) ----------------
    staff = {}
    for i, (u, st, d, title, office) in enumerate([
            ("prof.smith", "professor", "CS", "Professor of Software Engineering", "SCI-305"),
            ("prof.nour", "associate_professor", "CS", "Associate Professor of Data Science", "SCI-310"),
            ("ta.omar", "ta", "CS", "Teaching Assistant", "SCI-120"),
            ("hr.hana", "admin_staff", None, "HR Officer", "MAIN-010"),
            ("registrar", "admin_staff", None, "University Registrar", "MAIN-001"),
            ("facilities", "admin_staff", None, "Facilities Manager", "MAIN-020")], start=1):
        c.execute("INSERT INTO staff(user_id, employee_number, staff_type_id, department_id, title, office_location, hire_date)"
                  " VALUES (?,?,?,?,?,?,?)", (uid[u], f"EMP{i:04d}", lk("staff_type", st), dept.get(d), title, office, f"20{10 + i}-09-01"))
        staff[u] = c.lastrowid
    c.execute("INSERT INTO eav_value_varchar(attribute_id, entity_id, value) VALUES (?,?,?)", (attr("staff", "orcid"), staff["prof.smith"], "0000-0002-1825-0097"))

    # ---------------- Curriculum ----------------
    c.execute("INSERT INTO term(code, name, start_date, end_date, is_current) VALUES (?,?,?,?,1)",
              (f"FALL{today.year}", f"Fall {today.year}", f"{today.year}-09-15", f"{today.year + 1}-01-20"))
    term = c.lastrowid
    courses = [("CS101", "Introduction to Programming", 3, "CS", "Python fundamentals, control flow, functions."),
               ("CS201", "Data Structures", 3, "CS", "Lists, trees, graphs and complexity."),
               ("CS305", "Agile Software Engineering", 3, "CS", "Scrum, user stories, CI and testing."),
               ("CS340", "Machine Learning", 3, "CS", "Supervised and unsupervised learning."),
               ("BUS101", "Principles of Management", 3, "BUS", "Planning, organising, leading, controlling."),
               ("BUS210", "Entrepreneurship", 2, "BUS", "From idea to venture.")]
    for code, title, cr, d, desc in courses:
        c.execute("INSERT INTO course(code, title, credits, department_id, description) VALUES (?,?,?,?,?)", (code, title, cr, dept[d], desc))
    crs = {r[0]: r[1] for r in c.execute("SELECT code, id FROM course")}
    for p, cc, kind, yr in [("BSC-CS", "CS101", "core", 1), ("BSC-CS", "CS201", "core", 2), ("BSC-CS", "CS305", "core", 3),
                            ("BSC-CS", "CS340", "elective", 3), ("BSC-CS", "BUS210", "elective", 2),
                            ("BBA", "BUS101", "core", 1), ("BBA", "BUS210", "core", 2), ("BBA", "CS101", "elective", 1)]:
        c.execute("INSERT INTO program_course VALUES (?,?,?,?)", (prog[p], crs[cc], kind, yr))
    c.execute("INSERT INTO course_prerequisite VALUES (?,?)", (crs["CS201"], crs["CS101"]))
    c.execute("INSERT INTO course_prerequisite VALUES (?,?)", (crs["CS340"], crs["CS201"]))
    en = _id(conn, "SELECT o.id FROM eav_attribute_option o JOIN eav_attribute a ON a.id=o.attribute_id"
                   " JOIN eav_entity_type t ON t.id=a.entity_type_id WHERE t.code='course' AND a.code='language' AND o.code='en'")
    for cc in crs.values():
        c.execute("INSERT INTO eav_value_int(attribute_id, entity_id, value) VALUES (?,?,?)", (attr("course", "language"), cc, en))

    sections = {}
    for cc, sec, instr, rc, sched, cap, mode in [
            ("CS101", "A", "prof.smith", "M-101", "Sun/Tue 10:00-11:30", 40, "in_person"),
            ("CS305", "A", "prof.smith", "S-LAB1", "Mon/Wed 12:00-13:30", 30, "hybrid"),
            ("CS340", "A", "prof.nour", "M-101", "Thu 14:00-17:00", 30, "in_person"),
            ("BUS101", "A", "prof.nour", "M-201", "Sun 09:00-12:00", 100, "online")]:
        c.execute("INSERT INTO course_section(course_id, term_id, section_code, instructor_id, room_id, schedule, capacity, delivery_mode)"
                  " VALUES (?,?,?,?,?,?,?,?)", (crs[cc], term, sec, staff[instr], room[rc], sched, cap, mode))
        sections[cc] = c.lastrowid
    c.execute("INSERT INTO section_ta VALUES (?,?)", (sections["CS305"], staff["ta.omar"]))
    c.execute("INSERT INTO section_ta VALUES (?,?)", (sections["CS101"], staff["ta.omar"]))
    for s, cc in [("student.sara", "CS101"), ("student.sara", "CS305"), ("student.youssef", "CS101"),
                  ("student.youssef", "CS305"), ("student.mona", "BUS101")]:
        c.execute("INSERT INTO enrollment(student_id, section_id) VALUES (?,?)", (stu[s], sections[cc]))
    c.execute("INSERT INTO lms_integration(section_id, provider, external_course_id, course_url, last_synced_at)"
              " VALUES (?,?,?,?,datetime('now'))", (sections["CS305"], "moodle", "MDL-CS305-F", "https://lms.uni.example.edu/course/view.php?id=305"))
    for title, ctype, url, body, wk in [
            ("Scrum Guide (official)", "link", "https://scrumguides.org/", None, 1),
            ("Lecture 1 - Agile Manifesto", "video", "https://videos.uni.example.edu/cs305/l1", None, 1),
            ("Week 2 reading notes", "text", None, "Read chapters 2-3 and prepare a user story for your team project.", 2)]:
        c.execute("INSERT INTO learning_content(section_id, title, content_type, url, body, week_no, created_by) VALUES (?,?,?,?,?,?,?)",
                  (sections["CS305"], title, ctype, url, body, wk, uid["prof.smith"]))

    due = (now + timedelta(days=7)).strftime("%Y-%m-%d %H:%M")
    c.execute("INSERT INTO assessment(section_id, title, kind, description, max_score, weight_percent, due_at, is_published, grades_released, created_by)"
              " VALUES (?,?,?,?,?,?,?,1,1,?)", (sections["CS305"], "Assignment 1 - Product Backlog", "assignment",
                                                "Write a product backlog with at least 10 user stories.", 100, 20, due, uid["prof.smith"]))
    a1 = c.lastrowid
    c.execute("INSERT INTO assessment(section_id, title, kind, description, max_score, weight_percent, due_at, is_published, created_by)"
              " VALUES (?,?,?,?,?,?,?,1,?)", (sections["CS305"], "Quiz 1 - Scrum basics", "quiz", "Online quiz, auto-graded.", 3, 10, due, uid["prof.smith"]))
    q1 = c.lastrowid
    for prompt, opts in [("Who owns the Product Backlog?", [("Scrum Master", 0), ("Product Owner", 1), ("Developers", 0)]),
                         ("Maximum length of a Sprint?", [("One month", 1), ("Two months", 0), ("One week", 0)]),
                         ("Which event inspects the Increment with stakeholders?", [("Daily Scrum", 0), ("Sprint Review", 1), ("Retrospective", 0)])]:
        c.execute("INSERT INTO quiz_question(assessment_id, prompt, points) VALUES (?,?,1)", (q1, prompt))
        qid = c.lastrowid
        for text, ok in opts:
            c.execute("INSERT INTO quiz_option(question_id, text, is_correct) VALUES (?,?,?)", (qid, text, ok))
    c.execute("INSERT INTO assessment(section_id, title, kind, max_score, weight_percent, due_at, created_by) VALUES (?,?,?,?,?,?,?)",
              (sections["CS305"], "Final Exam", "final", 100, 40, (now + timedelta(days=40)).strftime("%Y-%m-%d %H:%M"), uid["prof.smith"]))
    c.execute("INSERT INTO submission(assessment_id, student_id, content, score, feedback, graded_by, graded_at)"
              " VALUES (?,?,?,?,?,?,datetime('now'))", (a1, stu["student.sara"], "https://github.com/sara/backlog", 92,
                                                       "Excellent acceptance criteria.", uid["prof.smith"]))
    c.execute("INSERT INTO submission(assessment_id, student_id, content) VALUES (?,?,?)",
              (a1, stu["student.youssef"], "Backlog attached as text: ..."))

    # ---------------- Staff module ----------------
    for u, day, s, e, loc in [("prof.smith", 0, "10:00", "12:00", "SCI-305"), ("prof.smith", 2, "13:00", "14:00", "SCI-305"),
                              ("prof.nour", 1, "11:00", "13:00", "SCI-310"), ("ta.omar", 3, "09:00", "11:00", "SCI-120")]:
        c.execute("INSERT INTO office_hour(staff_id, day_of_week, start_time, end_time, location) VALUES (?,?,?,?,?)",
                  (staff[u], day, s, e, loc))
    c.execute("INSERT INTO ta_duty(section_id, ta_staff_id, title, description, hours, due_date, created_by) VALUES (?,?,?,?,?,?,?)",
              (sections["CS305"], staff["ta.omar"], "Grade Assignment 1", "Use the rubric shared on the LMS.", 6,
               (today + timedelta(days=10)).isoformat(), uid["prof.smith"]))
    c.execute("INSERT INTO ta_duty(section_id, ta_staff_id, title, hours, status, created_by) VALUES (?,?,?,?,?,?)",
              (sections["CS101"], staff["ta.omar"], "Run weekly lab tutorial", 2, "in_progress", uid["prof.smith"]))
    c.execute("INSERT INTO performance_review(staff_id, reviewer_id, period, teaching_score, research_score, service_score, comments)"
              " VALUES (?,?,?,?,?,?,?)", (staff["prof.smith"], uid["hr.hana"], str(today.year - 1), 5, 4, 4, "Outstanding teaching evaluations."))
    for u, title, pt, venue, yr, doi in [
            ("prof.smith", "Scaling Scrum in University Software Projects", "journal", "Journal of Systems and Software", today.year - 1, "10.1000/jss.2025.001"),
            ("prof.nour", "Explainable Models for Student Success Prediction", "conference", "Learning Analytics Conference", today.year, "10.1000/lak.2026.042")]:
        c.execute("INSERT INTO research_publication(staff_id, title, pub_type_id, venue, year, doi) VALUES (?,?,?,?,?,?)",
                  (staff[u], title, lk("publication_type", pt), venue, yr, doi))
    c.execute("INSERT INTO professional_development(staff_id, title, provider, start_date, end_date, hours, status) VALUES (?,?,?,?,?,?,?)",
              (staff["prof.smith"], "Certified ScrumMaster", "Scrum Alliance", f"{today.year}-03-01", f"{today.year}-03-02", 16, "completed"))
    for u, gross in [("prof.smith", 42000), ("prof.nour", 38000), ("ta.omar", 12000), ("hr.hana", 15000)]:
        for m in (1, 2):
            p = (today.replace(day=1) - timedelta(days=28 * m)).strftime("%Y-%m")
            c.execute("INSERT INTO payroll_record(staff_id, period, gross, allowances, deductions, paid_on, source) VALUES (?,?,?,?,?,?,?)",
                      (staff[u], p, gross, gross * 0.1, gross * 0.15, p + "-28", "hr_import"))
    annual = _id(conn, "SELECT id FROM leave_type WHERE code='annual'")
    c.execute("INSERT INTO leave_request(staff_id, leave_type_id, start_date, end_date, reason) VALUES (?,?,?,?,?)",
              (staff["prof.nour"], annual, (today + timedelta(days=20)).isoformat(), (today + timedelta(days=24)).isoformat(), "Family trip"))
    for u in ("prof.smith", "prof.nour", "ta.omar"):
        c.execute("INSERT INTO staff_benefit(staff_id, benefit_id, coverage_level) VALUES (?,?,?)",
                  (staff[u], _id(conn, "SELECT id FROM benefit WHERE code='health'"), "family"))
    c.execute("INSERT INTO staff_benefit(staff_id, benefit_id) VALUES (?,?)", (staff["prof.smith"], _id(conn, "SELECT id FROM benefit WHERE code='pension'")))

    # ---------------- Community ----------------
    c.execute("INSERT INTO guardian_link(parent_user_id, student_id, relationship, is_verified) VALUES (?,?,'parent',1)",
              (uid["parent.ahmed"], stu["student.sara"]))
    c.execute("INSERT INTO conversation(subject, kind, student_id, created_by) VALUES (?,?,?,?)",
              ("Sara's progress in CS305", "parent_teacher", stu["student.sara"], uid["parent.ahmed"]))
    conv = c.lastrowid
    for u in ("parent.ahmed", "prof.smith"):
        c.execute("INSERT INTO conversation_participant(conversation_id, user_id) VALUES (?,?)", (conv, uid[u]))
    c.execute("INSERT INTO message(conversation_id, sender_id, body) VALUES (?,?,?)", (conv, uid["parent.ahmed"], "Hello Dr. Smith, how is Sara doing this term?"))
    c.execute("INSERT INTO message(conversation_id, sender_id, body) VALUES (?,?,?)", (conv, uid["prof.smith"], "Hello! Sara is doing very well - 92% on her first assignment."))
    c.execute("INSERT INTO meeting_request(student_user_id, staff_user_id, topic, requested_start, duration_minutes) VALUES (?,?,?,?,?)",
              (uid["student.youssef"], uid["prof.smith"], "Feedback on Assignment 1", (now + timedelta(days=2)).replace(hour=10).strftime("%Y-%m-%d %H:%M"), 20))
    c.execute("INSERT INTO forum_thread(course_id, title, author_id) VALUES (?,?,?)", (crs["CS305"], "Difference between epic and story?", uid["student.mona"]))
    th = c.lastrowid
    c.execute("INSERT INTO forum_post(thread_id, author_id, body) VALUES (?,?,?)", (th, uid["student.mona"], "When should something be an epic rather than a user story?"))
    c.execute("INSERT INTO forum_post(thread_id, author_id, body) VALUES (?,?,?)", (th, uid["ta.omar"], "An epic is too big for one sprint - split it into stories that each deliver value."))
    yesterday = (now - timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
    c.execute("INSERT INTO announcement(title, body, author_id, priority, is_pinned, publish_at) VALUES (?,?,?,?,1,?)",
              ("Welcome to the new University Portal", "All university services are now available in one place.", uid["admin"], "important", yesterday))
    c.execute("INSERT INTO announcement(title, body, author_id, audience_role, priority, publish_at) VALUES (?,?,?,?,?,?)",
              ("Course registration closes Friday", "Make sure you have enrolled in all of your core subjects.", uid["registrar"], "student", "urgent", yesterday))
    c.execute("INSERT INTO announcement(title, body, author_id, audience_role, publish_at) VALUES (?,?,?,?,?)",
              ("Parents' evening", "Meet your child's professors in the Grand Lecture Hall.", uid["registrar"], "parent", yesterday))
    for title, cat, loc, d, h, dl, cap in [("Orientation Day", "academic", "Grand Lecture Hall", 3, 10, 0, 200),
                                          ("Course drop deadline", "deadline", None, 12, 23, 1, None),
                                          ("Career Fair 2026", "career", "Main Building Atrium", 15, 11, 0, 300),
                                          ("Inter-faculty football final", "sports", "Campus Stadium", 9, 16, 0, None)]:
        s = (now + timedelta(days=d)).replace(hour=h).strftime("%Y-%m-%d %H:%M")
        e = None if dl else (now + timedelta(days=d)).replace(hour=h + 3).strftime("%Y-%m-%d %H:%M")
        c.execute("INSERT INTO event(title, category_id, location, start_at, end_at, is_deadline, capacity, organizer_id) VALUES (?,?,?,?,?,?,?,?)",
                  (title, lk("event_category", cat), loc, s, e, dl, cap, uid["registrar"]))

    # ---------------- Pure EAV demo entities ----------------
    def eav_entity(type_code, values):
        tid = _id(conn, "SELECT id FROM eav_entity_type WHERE code=?", (type_code,))
        c.execute("INSERT INTO eav_entity(entity_type_id, created_by) VALUES (?,?)", (tid, uid["admin"]))
        eid = c.lastrowid
        for code, (table, value) in values.items():
            c.execute(f"INSERT INTO eav_value_{table}(attribute_id, entity_id, value) VALUES (?,?,?)", (attr(type_code, code), eid, value))

    opt = lambda type_code, a, code: _id(conn, "SELECT o.id FROM eav_attribute_option o WHERE o.attribute_id=? AND o.code=?", (attr(type_code, a), code))
    eav_entity("student_club", {"name": ("varchar", "Robotics Club"), "category": ("int", opt("student_club", "category", "academic")),
                                "president_email": ("varchar", "robotics@uni.example.edu"), "members": ("int", 48),
                                "founded_on": ("datetime", "2019-10-01"), "description": ("text", "Builds robots for national competitions.")})
    eav_entity("student_club", {"name": ("varchar", "Drama Society"), "category": ("int", opt("student_club", "category", "cultural")),
                                "members": ("int", 25)})
    eav_entity("lab_safety_check", {"lab_code": ("varchar", "S-LAB2"), "inspected_on": ("datetime", today.isoformat()),
                                    "passed": ("int", 1), "score": ("decimal", 94.5), "findings": ("text", "Eye-wash station label replaced.")})

    c.execute("INSERT INTO notification(user_id, title, link) VALUES (?,?,?)", (uid["student.sara"], "Grade released: Assignment 1 - Product Backlog", "/curriculum/grades"))
    conn.commit()
