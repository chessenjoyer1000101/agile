-- =====================================================================
-- Migration 005 - Staff module (Sprint 3)
--   * Professor & TA management (directory, office hours, TA duties)
--   * Performance tracking (reviews, research publications, professional development)
--   * Payroll & HR integration (payslips, leave requests, benefits)
-- =====================================================================

CREATE TABLE office_hour (
    id          INTEGER PRIMARY KEY,
    staff_id    INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    day_of_week INTEGER NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),     -- 0 = Monday
    start_time  TEXT    NOT NULL CHECK (time(start_time) IS NOT NULL),
    end_time    TEXT    NOT NULL CHECK (time(end_time) IS NOT NULL),
    location    TEXT,
    CHECK (end_time > start_time)                                         -- BR-50
);

CREATE TABLE ta_duty (
    id          INTEGER PRIMARY KEY,
    section_id  INTEGER NOT NULL REFERENCES course_section(id) ON DELETE CASCADE,
    ta_staff_id INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    title       TEXT    NOT NULL,
    description TEXT,
    hours       REAL    CHECK (hours IS NULL OR hours > 0),
    due_date    TEXT    CHECK (due_date IS NULL OR date(due_date) IS NOT NULL),
    status      TEXT    NOT NULL DEFAULT 'todo' CHECK (status IN ('todo', 'in_progress', 'done')),
    created_by  INTEGER REFERENCES app_user(id) ON DELETE SET NULL
);
-- BR-51: a duty can only be given to a TA assigned to that section
CREATE TRIGGER trg_ta_duty_assigned BEFORE INSERT ON ta_duty
WHEN NOT EXISTS (SELECT 1 FROM section_ta WHERE section_id = NEW.section_id AND staff_id = NEW.ta_staff_id)
BEGIN SELECT RAISE(ABORT, 'BR-51: TA is not assigned to this section'); END;

CREATE TABLE performance_review (
    id             INTEGER PRIMARY KEY,
    staff_id       INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    reviewer_id    INTEGER NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    period         TEXT    NOT NULL,                                      -- e.g. '2026'
    teaching_score INTEGER NOT NULL CHECK (teaching_score BETWEEN 1 AND 5),
    research_score INTEGER NOT NULL CHECK (research_score BETWEEN 1 AND 5),
    service_score  INTEGER NOT NULL CHECK (service_score  BETWEEN 1 AND 5),
    overall_score  REAL GENERATED ALWAYS AS (round((teaching_score + research_score + service_score) / 3.0, 2)) STORED,
    comments       TEXT,
    created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (staff_id, period)                                             -- BR-52
);
-- BR-53: nobody reviews themselves
CREATE TRIGGER trg_review_not_self BEFORE INSERT ON performance_review
WHEN NEW.reviewer_id = (SELECT user_id FROM staff WHERE id = NEW.staff_id)
BEGIN SELECT RAISE(ABORT, 'BR-53: staff cannot review themselves'); END;

CREATE TABLE research_publication (
    id           INTEGER PRIMARY KEY,
    staff_id     INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    title        TEXT    NOT NULL,
    pub_type_id  INTEGER NOT NULL REFERENCES lookup(id) ON DELETE RESTRICT, -- lookup.category = 'publication_type'
    venue        TEXT,
    year         INTEGER NOT NULL CHECK (year BETWEEN 1950 AND 2100),
    doi          TEXT    UNIQUE,
    url          TEXT,
    abstract     TEXT,
    is_public    INTEGER NOT NULL DEFAULT 1 CHECK (is_public IN (0, 1))
);

CREATE TABLE professional_development (
    id          INTEGER PRIMARY KEY,
    staff_id    INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    title       TEXT    NOT NULL,
    provider    TEXT,
    start_date  TEXT    NOT NULL CHECK (date(start_date) IS NOT NULL),
    end_date    TEXT    CHECK (end_date IS NULL OR date(end_date) IS NOT NULL),
    hours       REAL    CHECK (hours IS NULL OR hours > 0),
    status      TEXT    NOT NULL DEFAULT 'planned' CHECK (status IN ('planned', 'in_progress', 'completed', 'cancelled')),
    CHECK (end_date IS NULL OR end_date >= start_date)
);

-- ---------------------------------------------------------------------
-- Payroll & HR
-- ---------------------------------------------------------------------
CREATE TABLE payroll_record (
    id          INTEGER PRIMARY KEY,
    staff_id    INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    period      TEXT    NOT NULL CHECK (period GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]'),
    gross       REAL    NOT NULL CHECK (gross >= 0),
    allowances  REAL    NOT NULL DEFAULT 0 CHECK (allowances >= 0),
    deductions  REAL    NOT NULL DEFAULT 0 CHECK (deductions >= 0),
    net         REAL GENERATED ALWAYS AS (round(gross + allowances - deductions, 2)) STORED,
    paid_on     TEXT    CHECK (paid_on IS NULL OR date(paid_on) IS NOT NULL),
    source      TEXT    NOT NULL DEFAULT 'manual' CHECK (source IN ('manual', 'hr_import')),
    UNIQUE (staff_id, period),                                            -- BR-54
    CHECK (deductions <= gross + allowances)                              -- BR-55
);

-- Change anticipation: leave policy (types & entitlement) is data.
CREATE TABLE leave_type (
    id                   INTEGER PRIMARY KEY,
    code                 TEXT    NOT NULL UNIQUE,
    name                 TEXT    NOT NULL,
    annual_days          INTEGER NOT NULL CHECK (annual_days >= 0),
    requires_document    INTEGER NOT NULL DEFAULT 0 CHECK (requires_document IN (0, 1))
);

CREATE TABLE leave_request (
    id            INTEGER PRIMARY KEY,
    staff_id      INTEGER NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
    leave_type_id INTEGER NOT NULL REFERENCES leave_type(id) ON DELETE RESTRICT,
    start_date    TEXT    NOT NULL CHECK (date(start_date) IS NOT NULL),
    end_date      TEXT    NOT NULL CHECK (date(end_date) IS NOT NULL),
    days          INTEGER GENERATED ALWAYS AS (CAST(julianday(end_date) - julianday(start_date) + 1 AS INTEGER)) STORED,
    reason        TEXT,
    status        TEXT    NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected', 'cancelled')),
    decided_by    INTEGER REFERENCES app_user(id) ON DELETE SET NULL,
    decided_at    TEXT,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK (end_date >= start_date)                                        -- BR-56
);

-- BR-57: a staff member cannot have two overlapping active leave requests
CREATE TRIGGER trg_leave_overlap BEFORE INSERT ON leave_request
WHEN EXISTS (SELECT 1 FROM leave_request l WHERE l.staff_id = NEW.staff_id AND l.status IN ('pending', 'approved')
               AND NEW.start_date <= l.end_date AND NEW.end_date >= l.start_date)
BEGIN SELECT RAISE(ABORT, 'BR-57: leave overlaps an existing request'); END;

-- BR-58: approved days of a type within a calendar year cannot exceed the entitlement
-- (days is recomputed here: generated columns are not available in NEW inside BEFORE triggers)
CREATE TRIGGER trg_leave_balance BEFORE UPDATE OF status ON leave_request
WHEN NEW.status = 'approved' AND OLD.status <> 'approved' AND
     CAST(julianday(NEW.end_date) - julianday(NEW.start_date) + 1 AS INTEGER) + COALESCE((SELECT SUM(days) FROM leave_request l
                           WHERE l.staff_id = NEW.staff_id AND l.leave_type_id = NEW.leave_type_id
                             AND l.status = 'approved' AND strftime('%Y', l.start_date) = strftime('%Y', NEW.start_date)), 0)
     > (SELECT annual_days FROM leave_type WHERE id = NEW.leave_type_id)
BEGIN SELECT RAISE(ABORT, 'BR-58: leave entitlement exceeded for this year'); END;

CREATE TABLE benefit (
    id          INTEGER PRIMARY KEY,
    code        TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    description TEXT,
    provider    TEXT
);
CREATE TABLE staff_benefit (
    staff_id       INTEGER NOT NULL REFERENCES staff(id)   ON DELETE CASCADE,
    benefit_id     INTEGER NOT NULL REFERENCES benefit(id) ON DELETE RESTRICT,
    coverage_level TEXT    NOT NULL DEFAULT 'individual' CHECK (coverage_level IN ('individual', 'family')),
    enrolled_on    TEXT    NOT NULL DEFAULT (date('now')),
    PRIMARY KEY (staff_id, benefit_id)
);

CREATE TRIGGER trg_staff_eav_cleanup AFTER DELETE ON staff BEGIN
    DELETE FROM eav_value_varchar  WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'staff');
    DELETE FROM eav_value_text     WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'staff');
    DELETE FROM eav_value_int      WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'staff');
    DELETE FROM eav_value_decimal  WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'staff');
    DELETE FROM eav_value_datetime WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'staff');
END;

INSERT INTO lookup (category, code, label, sort_order) VALUES
 ('publication_type', 'journal',    'Journal Article',   1),
 ('publication_type', 'conference', 'Conference Paper',  2),
 ('publication_type', 'book',       'Book / Chapter',    3),
 ('publication_type', 'report',     'Technical Report',  4);

INSERT INTO leave_type (code, name, annual_days, requires_document) VALUES
 ('annual',    'Annual Leave',    21, 0),
 ('sick',      'Sick Leave',      14, 1),
 ('research',  'Research Leave',  30, 0),
 ('unpaid',    'Unpaid Leave',    60, 0);

INSERT INTO benefit (code, name, description, provider) VALUES
 ('health',  'Health Insurance',     'Medical, dental and vision coverage', 'National Health Co.'),
 ('pension', 'Pension Plan',         'Employer-matched retirement plan',    'University Pension Fund'),
 ('tuition', 'Tuition Waiver',       'Tuition waiver for staff and dependants', 'University'),
 ('gym',     'Campus Gym Membership','Free access to campus sport facilities',  'University Sports Centre');
