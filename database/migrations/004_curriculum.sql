-- =====================================================================
-- Migration 004 - Curriculum module (Sprint 2)
--   * Core & elective subject management (catalogue, programs, prerequisites)
--   * Technology integration (LMS links, online content)
--   * Assessment & evaluation (assignments, quizzes, exams, grades, feedback)
-- Staff table is needed for instructors, so it is created here and extended
-- by the Staff module in migration 005.
-- =====================================================================

CREATE TABLE staff (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL UNIQUE REFERENCES app_user(id) ON DELETE CASCADE,
    employee_number TEXT    NOT NULL UNIQUE,
    staff_type_id   INTEGER NOT NULL REFERENCES lookup(id) ON DELETE RESTRICT,  -- lookup.category = 'staff_type'
    department_id   INTEGER REFERENCES department(id) ON DELETE SET NULL,
    title           TEXT,
    office_location TEXT,
    hire_date       TEXT    CHECK (hire_date IS NULL OR date(hire_date) IS NOT NULL),
    is_active       INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE term (
    id         INTEGER PRIMARY KEY,
    code       TEXT    NOT NULL UNIQUE,
    name       TEXT    NOT NULL,
    start_date TEXT    NOT NULL CHECK (date(start_date) IS NOT NULL),
    end_date   TEXT    NOT NULL CHECK (date(end_date) IS NOT NULL),
    is_current INTEGER NOT NULL DEFAULT 0 CHECK (is_current IN (0, 1)),
    CHECK (end_date > start_date)
);
-- BR-30: only one current term
CREATE UNIQUE INDEX ux_term_current ON term(is_current) WHERE is_current = 1;

CREATE TABLE course (
    id            INTEGER PRIMARY KEY,
    code          TEXT    NOT NULL UNIQUE CHECK (length(code) BETWEEN 3 AND 12),
    title         TEXT    NOT NULL,
    description   TEXT,
    credits       INTEGER NOT NULL CHECK (credits BETWEEN 1 AND 12),       -- BR-31
    department_id INTEGER NOT NULL REFERENCES department(id) ON DELETE RESTRICT,
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

-- Change anticipation: "core" vs "elective" is a property of the
-- (program, course) pair, not of the course -> the same course can be core
-- for CS and elective for IS without duplication.
CREATE TABLE program_course (
    program_id       INTEGER NOT NULL REFERENCES program(id) ON DELETE CASCADE,
    course_id        INTEGER NOT NULL REFERENCES course(id)  ON DELETE CASCADE,
    course_kind      TEXT    NOT NULL CHECK (course_kind IN ('core', 'elective')),
    recommended_year INTEGER CHECK (recommended_year IS NULL OR recommended_year BETWEEN 1 AND 7),
    PRIMARY KEY (program_id, course_id)
);

CREATE TABLE course_prerequisite (
    course_id       INTEGER NOT NULL REFERENCES course(id) ON DELETE CASCADE,
    prerequisite_id INTEGER NOT NULL REFERENCES course(id) ON DELETE CASCADE,
    PRIMARY KEY (course_id, prerequisite_id),
    CHECK (course_id <> prerequisite_id)                                   -- BR-32
);

CREATE TABLE course_section (
    id            INTEGER PRIMARY KEY,
    course_id     INTEGER NOT NULL REFERENCES course(id) ON DELETE RESTRICT,
    term_id       INTEGER NOT NULL REFERENCES term(id)   ON DELETE RESTRICT,
    section_code  TEXT    NOT NULL,
    instructor_id INTEGER REFERENCES staff(id) ON DELETE SET NULL,
    room_id       INTEGER REFERENCES room(id)  ON DELETE SET NULL,
    schedule      TEXT,
    capacity      INTEGER NOT NULL CHECK (capacity > 0),
    delivery_mode TEXT    NOT NULL DEFAULT 'in_person' CHECK (delivery_mode IN ('in_person', 'online', 'hybrid')),
    UNIQUE (course_id, term_id, section_code)
);

CREATE TABLE section_ta (
    section_id INTEGER NOT NULL REFERENCES course_section(id) ON DELETE CASCADE,
    staff_id   INTEGER NOT NULL REFERENCES staff(id)          ON DELETE CASCADE,
    PRIMARY KEY (section_id, staff_id)
);

CREATE TABLE enrollment (
    id          INTEGER PRIMARY KEY,
    student_id  INTEGER NOT NULL REFERENCES student(id)        ON DELETE CASCADE,
    section_id  INTEGER NOT NULL REFERENCES course_section(id) ON DELETE RESTRICT,
    status      TEXT    NOT NULL DEFAULT 'enrolled' CHECK (status IN ('enrolled', 'dropped', 'completed')),
    enrolled_at TEXT    NOT NULL DEFAULT (datetime('now')),
    final_percent REAL  CHECK (final_percent IS NULL OR final_percent BETWEEN 0 AND 100),
    letter_grade  TEXT,
    UNIQUE (student_id, section_id)                                        -- BR-33
);

-- BR-34: a section cannot be over-enrolled
CREATE TRIGGER trg_enrollment_capacity BEFORE INSERT ON enrollment
WHEN (SELECT COUNT(*) FROM enrollment WHERE section_id = NEW.section_id AND status = 'enrolled')
     >= (SELECT capacity FROM course_section WHERE id = NEW.section_id)
BEGIN SELECT RAISE(ABORT, 'BR-34: section is full'); END;

-- BR-35: only active students can enrol
CREATE TRIGGER trg_enrollment_active_student BEFORE INSERT ON enrollment
WHEN (SELECT status FROM student WHERE id = NEW.student_id) <> 'active'
BEGIN SELECT RAISE(ABORT, 'BR-35: only active students can enrol'); END;

-- BR-36: all prerequisites must have been completed first
CREATE TRIGGER trg_enrollment_prerequisites BEFORE INSERT ON enrollment
WHEN EXISTS (
    SELECT 1 FROM course_prerequisite p
     WHERE p.course_id = (SELECT course_id FROM course_section WHERE id = NEW.section_id)
       AND NOT EXISTS (SELECT 1 FROM enrollment e JOIN course_section s ON s.id = e.section_id
                        WHERE e.student_id = NEW.student_id AND s.course_id = p.prerequisite_id
                          AND e.status = 'completed' AND e.letter_grade IS NOT NULL AND e.letter_grade <> 'F'))
BEGIN SELECT RAISE(ABORT, 'BR-36: prerequisite courses not completed'); END;

-- Change anticipation: the grading scale is data, not code.
CREATE TABLE grade_scale (
    id           INTEGER PRIMARY KEY,
    letter       TEXT NOT NULL UNIQUE,
    min_percent  REAL NOT NULL CHECK (min_percent BETWEEN 0 AND 100),
    max_percent  REAL NOT NULL CHECK (max_percent BETWEEN 0 AND 100),
    grade_points REAL NOT NULL CHECK (grade_points BETWEEN 0 AND 4),
    CHECK (min_percent <= max_percent)
);

-- ---------------------------------------------------------------------
-- Technology integration (LMS)
-- ---------------------------------------------------------------------
CREATE TABLE lms_integration (
    id                 INTEGER PRIMARY KEY,
    section_id         INTEGER NOT NULL UNIQUE REFERENCES course_section(id) ON DELETE CASCADE,
    provider           TEXT    NOT NULL CHECK (provider IN ('moodle', 'canvas', 'blackboard', 'google_classroom', 'internal')),
    external_course_id TEXT,
    course_url         TEXT,
    sync_enabled       INTEGER NOT NULL DEFAULT 1 CHECK (sync_enabled IN (0, 1)),
    last_synced_at     TEXT
);

CREATE TABLE learning_content (
    id           INTEGER PRIMARY KEY,
    section_id   INTEGER NOT NULL REFERENCES course_section(id) ON DELETE CASCADE,
    title        TEXT    NOT NULL,
    content_type TEXT    NOT NULL CHECK (content_type IN ('document', 'video', 'audio', 'link', 'text')),
    url          TEXT,
    body         TEXT,
    week_no      INTEGER CHECK (week_no IS NULL OR week_no BETWEEN 1 AND 20),
    created_by   INTEGER NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK (url IS NOT NULL OR body IS NOT NULL)                            -- BR-37
);

-- ---------------------------------------------------------------------
-- Assessment & evaluation
-- ---------------------------------------------------------------------
CREATE TABLE assessment (
    id             INTEGER PRIMARY KEY,
    section_id     INTEGER NOT NULL REFERENCES course_section(id) ON DELETE CASCADE,
    title          TEXT    NOT NULL,
    kind           TEXT    NOT NULL CHECK (kind IN ('assignment', 'quiz', 'midterm', 'final', 'project')),
    description    TEXT,
    max_score      REAL    NOT NULL CHECK (max_score > 0),
    weight_percent REAL    NOT NULL CHECK (weight_percent > 0 AND weight_percent <= 100),
    due_at         TEXT    CHECK (due_at IS NULL OR datetime(due_at) IS NOT NULL),
    is_published   INTEGER NOT NULL DEFAULT 0 CHECK (is_published IN (0, 1)),   -- visible to students
    grades_released INTEGER NOT NULL DEFAULT 0 CHECK (grades_released IN (0, 1)),
    created_by     INTEGER NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    created_at     TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- BR-38: total weight of a section's assessments cannot exceed 100 %
CREATE TRIGGER trg_assessment_weight_ins BEFORE INSERT ON assessment
WHEN NEW.weight_percent + COALESCE((SELECT SUM(weight_percent) FROM assessment WHERE section_id = NEW.section_id), 0) > 100
BEGIN SELECT RAISE(ABORT, 'BR-38: total assessment weight would exceed 100%'); END;
CREATE TRIGGER trg_assessment_weight_upd BEFORE UPDATE OF weight_percent ON assessment
WHEN NEW.weight_percent + COALESCE((SELECT SUM(weight_percent) FROM assessment WHERE section_id = NEW.section_id AND id <> NEW.id), 0) > 100
BEGIN SELECT RAISE(ABORT, 'BR-38: total assessment weight would exceed 100%'); END;

CREATE TABLE quiz_question (
    id            INTEGER PRIMARY KEY,
    assessment_id INTEGER NOT NULL REFERENCES assessment(id) ON DELETE CASCADE,
    prompt        TEXT    NOT NULL,
    points        REAL    NOT NULL DEFAULT 1 CHECK (points > 0),
    sort_order    INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE quiz_option (
    id          INTEGER PRIMARY KEY,
    question_id INTEGER NOT NULL REFERENCES quiz_question(id) ON DELETE CASCADE,
    text        TEXT    NOT NULL,
    is_correct  INTEGER NOT NULL DEFAULT 0 CHECK (is_correct IN (0, 1))
);

CREATE TABLE submission (
    id            INTEGER PRIMARY KEY,
    assessment_id INTEGER NOT NULL REFERENCES assessment(id) ON DELETE CASCADE,
    student_id    INTEGER NOT NULL REFERENCES student(id)    ON DELETE CASCADE,
    content       TEXT,
    submitted_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    score         REAL    CHECK (score IS NULL OR score >= 0),
    feedback      TEXT,
    graded_by     INTEGER REFERENCES app_user(id) ON DELETE SET NULL,
    graded_at     TEXT,
    UNIQUE (assessment_id, student_id)                                     -- BR-39
);

-- BR-40: a score can never exceed the assessment maximum
CREATE TRIGGER trg_submission_score_ins BEFORE INSERT ON submission
WHEN NEW.score IS NOT NULL AND NEW.score > (SELECT max_score FROM assessment WHERE id = NEW.assessment_id)
BEGIN SELECT RAISE(ABORT, 'BR-40: score exceeds the maximum score'); END;
CREATE TRIGGER trg_submission_score_upd BEFORE UPDATE OF score ON submission
WHEN NEW.score IS NOT NULL AND NEW.score > (SELECT max_score FROM assessment WHERE id = NEW.assessment_id)
BEGIN SELECT RAISE(ABORT, 'BR-40: score exceeds the maximum score'); END;

-- BR-41: students can only submit to assessments of sections they are enrolled in
CREATE TRIGGER trg_submission_enrolled BEFORE INSERT ON submission
WHEN NOT EXISTS (SELECT 1 FROM enrollment e JOIN assessment a ON a.section_id = e.section_id
                  WHERE a.id = NEW.assessment_id AND e.student_id = NEW.student_id AND e.status <> 'dropped')
BEGIN SELECT RAISE(ABORT, 'BR-41: student is not enrolled in this section'); END;

CREATE TABLE quiz_answer (
    submission_id INTEGER NOT NULL REFERENCES submission(id)    ON DELETE CASCADE,
    question_id   INTEGER NOT NULL REFERENCES quiz_question(id) ON DELETE CASCADE,
    option_id     INTEGER REFERENCES quiz_option(id) ON DELETE SET NULL,
    PRIMARY KEY (submission_id, question_id)
);

-- Booking -> section link (logical FK for class bookings, see 003)
CREATE TRIGGER trg_booking_section_fk BEFORE INSERT ON booking
WHEN NEW.section_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM course_section WHERE id = NEW.section_id)
BEGIN SELECT RAISE(ABORT, 'FK: booking.section_id references a missing course section'); END;

CREATE TRIGGER trg_course_eav_cleanup AFTER DELETE ON course BEGIN
    DELETE FROM eav_value_varchar  WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'course');
    DELETE FROM eav_value_text     WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'course');
    DELETE FROM eav_value_int      WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'course');
    DELETE FROM eav_value_decimal  WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'course');
    DELETE FROM eav_value_datetime WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'course');
END;

INSERT INTO lookup (category, code, label, sort_order) VALUES
 ('staff_type', 'professor',           'Professor',           1),
 ('staff_type', 'associate_professor', 'Associate Professor', 2),
 ('staff_type', 'assistant_professor', 'Assistant Professor', 3),
 ('staff_type', 'lecturer',            'Lecturer',            4),
 ('staff_type', 'ta',                  'Teaching Assistant',  5),
 ('staff_type', 'admin_staff',         'Administrative Staff',6);

INSERT INTO grade_scale (letter, min_percent, max_percent, grade_points) VALUES
 ('A',  90, 100,   4.0),
 ('B+', 85, 89.99, 3.5),
 ('B',  80, 84.99, 3.0),
 ('C+', 75, 79.99, 2.5),
 ('C',  70, 74.99, 2.0),
 ('D',  60, 69.99, 1.0),
 ('F',   0, 59.99, 0.0);
