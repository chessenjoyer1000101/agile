-- =====================================================================
-- Migration 003 - Facilities module (Sprint 1)
--   * Classroom & laboratory management (rooms, bookings, maintenance)
--   * Administrative office automation (students, programs, admissions,
--     transcript requests)
--   * Resource allocation (equipment, licences, ... -> departments/staff/students)
-- =====================================================================

CREATE TABLE building (
    id       INTEGER PRIMARY KEY,
    code     TEXT NOT NULL UNIQUE,
    name     TEXT NOT NULL,
    address  TEXT
);

CREATE TABLE room (
    id            INTEGER PRIMARY KEY,
    building_id   INTEGER NOT NULL REFERENCES building(id) ON DELETE RESTRICT,
    code          TEXT    NOT NULL UNIQUE,
    name          TEXT    NOT NULL,
    room_type_id  INTEGER NOT NULL REFERENCES lookup(id) ON DELETE RESTRICT,   -- lookup.category = 'room_type'
    capacity      INTEGER NOT NULL CHECK (capacity > 0),                        -- BR-10
    department_id INTEGER REFERENCES department(id) ON DELETE SET NULL,
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE booking (
    id               INTEGER PRIMARY KEY,
    room_id          INTEGER NOT NULL REFERENCES room(id) ON DELETE CASCADE,
    booked_by        INTEGER NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    title            TEXT    NOT NULL,
    purpose_id       INTEGER NOT NULL REFERENCES lookup(id) ON DELETE RESTRICT, -- lookup.category = 'booking_purpose'
    section_id       INTEGER,                                                   -- FK added logically (course_section created in 004)
    start_at         TEXT    NOT NULL CHECK (datetime(start_at) IS NOT NULL),
    end_at           TEXT    NOT NULL CHECK (datetime(end_at) IS NOT NULL),
    attendees        INTEGER NOT NULL DEFAULT 1 CHECK (attendees > 0),
    status           TEXT    NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected', 'cancelled')),
    recurrence_group TEXT,
    created_at       TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK (end_at > start_at)                                                   -- BR-11
);
CREATE INDEX ix_booking_room_time ON booking(room_id, start_at, end_at);

-- BR-12: no double booking - an active booking cannot overlap another active booking in the same room
CREATE TRIGGER trg_booking_no_overlap_ins BEFORE INSERT ON booking
WHEN NEW.status IN ('pending', 'approved') AND EXISTS (
    SELECT 1 FROM booking b WHERE b.room_id = NEW.room_id AND b.status IN ('pending', 'approved')
      AND NEW.start_at < b.end_at AND NEW.end_at > b.start_at)
BEGIN SELECT RAISE(ABORT, 'BR-12: room is already booked for this time slot'); END;

CREATE TRIGGER trg_booking_no_overlap_upd BEFORE UPDATE OF start_at, end_at, room_id, status ON booking
WHEN NEW.status IN ('pending', 'approved') AND EXISTS (
    SELECT 1 FROM booking b WHERE b.room_id = NEW.room_id AND b.id <> NEW.id AND b.status IN ('pending', 'approved')
      AND NEW.start_at < b.end_at AND NEW.end_at > b.start_at)
BEGIN SELECT RAISE(ABORT, 'BR-12: room is already booked for this time slot'); END;

-- BR-13: attendees can never exceed the room capacity
CREATE TRIGGER trg_booking_capacity BEFORE INSERT ON booking
WHEN NEW.attendees > (SELECT capacity FROM room WHERE id = NEW.room_id)
BEGIN SELECT RAISE(ABORT, 'BR-13: attendees exceed room capacity'); END;

-- BR-14: inactive rooms (under maintenance / decommissioned) cannot be booked
CREATE TRIGGER trg_booking_active_room BEFORE INSERT ON booking
WHEN (SELECT is_active FROM room WHERE id = NEW.room_id) = 0
BEGIN SELECT RAISE(ABORT, 'BR-14: room is not active and cannot be booked'); END;

CREATE TABLE maintenance_request (
    id          INTEGER PRIMARY KEY,
    room_id     INTEGER NOT NULL REFERENCES room(id) ON DELETE CASCADE,
    reported_by INTEGER NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    assigned_to INTEGER REFERENCES app_user(id) ON DELETE SET NULL,
    title       TEXT    NOT NULL,
    description TEXT,
    priority    TEXT    NOT NULL DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high', 'critical')),
    status      TEXT    NOT NULL DEFAULT 'open'   CHECK (status IN ('open', 'in_progress', 'resolved', 'closed')),
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    resolved_at TEXT,
    CHECK ((status IN ('resolved', 'closed')) = (resolved_at IS NOT NULL))     -- BR-15
);

-- ---------------------------------------------------------------------
-- Administrative office automation
-- ---------------------------------------------------------------------
CREATE TABLE program (
    id                     INTEGER PRIMARY KEY,
    code                   TEXT    NOT NULL UNIQUE,
    name                   TEXT    NOT NULL,
    department_id          INTEGER NOT NULL REFERENCES department(id) ON DELETE RESTRICT,
    degree_level           TEXT    NOT NULL CHECK (degree_level IN ('diploma', 'bachelor', 'master', 'doctorate')),
    total_credits_required INTEGER NOT NULL CHECK (total_credits_required > 0),
    is_active              INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE student (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL UNIQUE REFERENCES app_user(id) ON DELETE CASCADE,
    student_number  TEXT    NOT NULL UNIQUE CHECK (length(student_number) >= 5),
    program_id      INTEGER NOT NULL REFERENCES program(id) ON DELETE RESTRICT,
    enrollment_year INTEGER NOT NULL CHECK (enrollment_year BETWEEN 1990 AND 2100),
    date_of_birth   TEXT    CHECK (date_of_birth IS NULL OR date(date_of_birth) IS NOT NULL),
    status          TEXT    NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'graduated', 'withdrawn'))
);

CREATE TABLE admission_application (
    id              INTEGER PRIMARY KEY,
    applicant_name  TEXT    NOT NULL,
    email           TEXT    NOT NULL CHECK (email LIKE '%_@_%._%'),
    phone           TEXT,
    program_id      INTEGER NOT NULL REFERENCES program(id) ON DELETE RESTRICT,
    previous_gpa    REAL    CHECK (previous_gpa IS NULL OR previous_gpa BETWEEN 0 AND 4),
    statement       TEXT,
    status          TEXT    NOT NULL DEFAULT 'submitted' CHECK (status IN ('submitted', 'under_review', 'accepted', 'rejected', 'waitlisted')),
    submitted_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    reviewed_by     INTEGER REFERENCES app_user(id) ON DELETE SET NULL,
    decision_notes  TEXT,
    student_id      INTEGER REFERENCES student(id) ON DELETE SET NULL,
    CHECK (student_id IS NULL OR status = 'accepted')                          -- BR-16
);
-- BR-17: one open application per applicant e-mail and program
CREATE UNIQUE INDEX ux_admission_open ON admission_application(email, program_id)
    WHERE status IN ('submitted', 'under_review', 'waitlisted');

CREATE TABLE transcript_request (
    id           INTEGER PRIMARY KEY,
    student_id   INTEGER NOT NULL REFERENCES student(id) ON DELETE CASCADE,
    requested_by INTEGER NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    purpose      TEXT,
    status       TEXT    NOT NULL DEFAULT 'requested' CHECK (status IN ('requested', 'issued', 'rejected')),
    requested_at TEXT    NOT NULL DEFAULT (datetime('now')),
    issued_at    TEXT,
    CHECK ((status = 'issued') = (issued_at IS NOT NULL))
);

-- ---------------------------------------------------------------------
-- Resource allocation
-- ---------------------------------------------------------------------
CREATE TABLE resource (
    id               INTEGER PRIMARY KEY,
    code             TEXT    NOT NULL UNIQUE,
    name             TEXT    NOT NULL,
    resource_type_id INTEGER NOT NULL REFERENCES lookup(id) ON DELETE RESTRICT,  -- lookup.category = 'resource_type'
    total_quantity   INTEGER NOT NULL CHECK (total_quantity >= 0),
    owner_department_id INTEGER REFERENCES department(id) ON DELETE SET NULL,
    is_active        INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE resource_allocation (
    id              INTEGER PRIMARY KEY,
    resource_id     INTEGER NOT NULL REFERENCES resource(id) ON DELETE RESTRICT,
    target_type     TEXT    NOT NULL CHECK (target_type IN ('department', 'staff', 'student')),
    department_id   INTEGER REFERENCES department(id) ON DELETE RESTRICT,
    user_id         INTEGER REFERENCES app_user(id) ON DELETE RESTRICT,
    quantity        INTEGER NOT NULL CHECK (quantity > 0),
    allocated_by    INTEGER NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    allocated_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    due_back        TEXT    CHECK (due_back IS NULL OR date(due_back) IS NOT NULL),
    returned_at     TEXT,
    notes           TEXT,
    -- BR-18: exactly one target, consistent with target_type
    CHECK ((target_type = 'department' AND department_id IS NOT NULL AND user_id IS NULL) OR
           (target_type IN ('staff', 'student') AND user_id IS NOT NULL AND department_id IS NULL))
);

-- BR-19: active allocations can never exceed the stock of a resource
CREATE TRIGGER trg_allocation_stock BEFORE INSERT ON resource_allocation
WHEN NEW.quantity + COALESCE((SELECT SUM(quantity) FROM resource_allocation
                               WHERE resource_id = NEW.resource_id AND returned_at IS NULL), 0)
     > (SELECT total_quantity FROM resource WHERE id = NEW.resource_id)
BEGIN SELECT RAISE(ABORT, 'BR-19: not enough units of this resource available'); END;

-- BR-20: stock cannot be reduced below what is currently allocated
CREATE TRIGGER trg_resource_stock_floor BEFORE UPDATE OF total_quantity ON resource
WHEN NEW.total_quantity < COALESCE((SELECT SUM(quantity) FROM resource_allocation
                                     WHERE resource_id = NEW.id AND returned_at IS NULL), 0)
BEGIN SELECT RAISE(ABORT, 'BR-20: total quantity is lower than units currently allocated'); END;

-- EAV clean-up for hybrid entities of this module
CREATE TRIGGER trg_room_eav_cleanup AFTER DELETE ON room BEGIN
    DELETE FROM eav_value_varchar  WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'room');
    DELETE FROM eav_value_text     WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'room');
    DELETE FROM eav_value_int      WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'room');
    DELETE FROM eav_value_decimal  WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'room');
    DELETE FROM eav_value_datetime WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'room');
END;
CREATE TRIGGER trg_resource_eav_cleanup AFTER DELETE ON resource BEGIN
    DELETE FROM eav_value_varchar  WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'resource');
    DELETE FROM eav_value_text     WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'resource');
    DELETE FROM eav_value_int      WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'resource');
    DELETE FROM eav_value_decimal  WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'resource');
    DELETE FROM eav_value_datetime WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'resource');
END;

-- Code lists for this module (extensible from Admin > Lookups)
INSERT INTO lookup (category, code, label, sort_order) VALUES
 ('room_type', 'classroom',    'Classroom',        1),
 ('room_type', 'lab',          'Laboratory',       2),
 ('room_type', 'lecture_hall', 'Lecture Hall',     3),
 ('room_type', 'meeting_room', 'Meeting Room',     4),
 ('booking_purpose', 'class',   'Class',   1),
 ('booking_purpose', 'exam',    'Exam',    2),
 ('booking_purpose', 'event',   'Event',   3),
 ('booking_purpose', 'meeting', 'Meeting', 4),
 ('resource_type', 'equipment',        'Equipment',        1),
 ('resource_type', 'software_license', 'Software Licence', 2),
 ('resource_type', 'furniture',        'Furniture',        3);
