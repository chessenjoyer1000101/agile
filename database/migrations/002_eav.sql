-- =====================================================================
-- Migration 002 - Entity-Attribute-Value (EAV) engine (Sprint 0)
--
-- Two storage strategies are supported (see docs/06_EAV_Model.md):
--   storage = 'table' : HYBRID. Stable core columns live in a normal table
--                       (room, course, staff, ...). Volatile / department-
--                       specific attributes live in EAV. entity_id = row id
--                       of the base table.
--   storage = 'eav'   : PURE EAV. The entity itself is a row in eav_entity
--                       (e.g. student clubs, lab safety inspections) - a new
--                       business object can be introduced with ZERO DDL.
--
-- Values are stored in typed tables (varchar, text, int, decimal, datetime)
-- so that every value keeps a real SQL type, can be indexed, compared and
-- validated by the database.
-- =====================================================================

CREATE TABLE eav_entity_type (
    id          INTEGER PRIMARY KEY,
    code        TEXT    NOT NULL UNIQUE CHECK (code = lower(code) AND code NOT GLOB '*[^a-z0-9_]*'),
    name        TEXT    NOT NULL,
    storage     TEXT    NOT NULL DEFAULT 'eav' CHECK (storage IN ('table', 'eav')),
    base_table  TEXT,
    description TEXT,
    is_system   INTEGER NOT NULL DEFAULT 0 CHECK (is_system IN (0, 1)),
    created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
    -- a hybrid type must name its base table, a pure EAV type must not
    CHECK ((storage = 'table' AND base_table IS NOT NULL) OR (storage = 'eav' AND base_table IS NULL))
);

CREATE TABLE eav_attribute_group (
    id             INTEGER PRIMARY KEY,
    entity_type_id INTEGER NOT NULL REFERENCES eav_entity_type(id) ON DELETE CASCADE,
    name           TEXT    NOT NULL,
    sort_order     INTEGER NOT NULL DEFAULT 0,
    UNIQUE (entity_type_id, name)
);

CREATE TABLE eav_attribute (
    id                 INTEGER PRIMARY KEY,
    entity_type_id     INTEGER NOT NULL REFERENCES eav_entity_type(id) ON DELETE CASCADE,
    group_id           INTEGER REFERENCES eav_attribute_group(id) ON DELETE SET NULL,
    code               TEXT    NOT NULL CHECK (code = lower(code) AND code NOT GLOB '*[^a-z0-9_]*' AND length(code) BETWEEN 2 AND 40),
    label              TEXT    NOT NULL,
    backend_type       TEXT    NOT NULL CHECK (backend_type IN ('varchar', 'text', 'int', 'decimal', 'datetime')),
    frontend_input     TEXT    NOT NULL CHECK (frontend_input IN ('text', 'textarea', 'email', 'url', 'number', 'decimal', 'boolean', 'select', 'date', 'datetime')),
    is_required        INTEGER NOT NULL DEFAULT 0 CHECK (is_required IN (0, 1)),
    is_unique          INTEGER NOT NULL DEFAULT 0 CHECK (is_unique IN (0, 1)),
    is_searchable      INTEGER NOT NULL DEFAULT 1 CHECK (is_searchable IN (0, 1)),
    is_visible_in_list INTEGER NOT NULL DEFAULT 0 CHECK (is_visible_in_list IN (0, 1)),
    default_value      TEXT,
    validation_regex   TEXT,
    min_value          REAL,
    max_value          REAL,
    help_text          TEXT,
    sort_order         INTEGER NOT NULL DEFAULT 0,
    is_active          INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at         TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (entity_type_id, code),
    CHECK (min_value IS NULL OR max_value IS NULL OR min_value <= max_value),
    -- Rule EAV-01: the UI widget must be compatible with the storage type
    CHECK (
        (frontend_input IN ('text', 'email', 'url')        AND backend_type = 'varchar') OR
        (frontend_input = 'textarea'                       AND backend_type = 'text')    OR
        (frontend_input IN ('number', 'boolean', 'select') AND backend_type = 'int')     OR
        (frontend_input = 'decimal'                        AND backend_type = 'decimal') OR
        (frontend_input IN ('date', 'datetime')            AND backend_type = 'datetime')
    )
);

CREATE TABLE eav_attribute_option (
    id           INTEGER PRIMARY KEY,
    attribute_id INTEGER NOT NULL REFERENCES eav_attribute(id) ON DELETE CASCADE,
    code         TEXT    NOT NULL,
    label        TEXT    NOT NULL,
    sort_order   INTEGER NOT NULL DEFAULT 0,
    UNIQUE (attribute_id, code)
);

-- Pure-EAV entity instances
CREATE TABLE eav_entity (
    id             INTEGER PRIMARY KEY,
    entity_type_id INTEGER NOT NULL REFERENCES eav_entity_type(id) ON DELETE CASCADE,
    created_by     INTEGER REFERENCES app_user(id) ON DELETE SET NULL,
    created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    deleted_at     TEXT
);
CREATE INDEX ix_eav_entity_type ON eav_entity(entity_type_id);

-- ---------------------------------------------------------------------
-- Typed value tables: one row per (attribute, entity)
-- ---------------------------------------------------------------------
CREATE TABLE eav_value_varchar (
    id           INTEGER PRIMARY KEY,
    attribute_id INTEGER NOT NULL REFERENCES eav_attribute(id) ON DELETE CASCADE,
    entity_id    INTEGER NOT NULL,
    value        TEXT    CHECK (value IS NULL OR length(value) <= 255),
    updated_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (attribute_id, entity_id)
);
CREATE TABLE eav_value_text (
    id           INTEGER PRIMARY KEY,
    attribute_id INTEGER NOT NULL REFERENCES eav_attribute(id) ON DELETE CASCADE,
    entity_id    INTEGER NOT NULL,
    value        TEXT,
    updated_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (attribute_id, entity_id)
);
CREATE TABLE eav_value_int (
    id           INTEGER PRIMARY KEY,
    attribute_id INTEGER NOT NULL REFERENCES eav_attribute(id) ON DELETE CASCADE,
    entity_id    INTEGER NOT NULL,
    value        INTEGER CHECK (value IS NULL OR typeof(value) = 'integer'),
    updated_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (attribute_id, entity_id)
);
CREATE TABLE eav_value_decimal (
    id           INTEGER PRIMARY KEY,
    attribute_id INTEGER NOT NULL REFERENCES eav_attribute(id) ON DELETE CASCADE,
    entity_id    INTEGER NOT NULL,
    value        REAL    CHECK (value IS NULL OR typeof(value) IN ('real', 'integer')),
    updated_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (attribute_id, entity_id)
);
CREATE TABLE eav_value_datetime (
    id           INTEGER PRIMARY KEY,
    attribute_id INTEGER NOT NULL REFERENCES eav_attribute(id) ON DELETE CASCADE,
    entity_id    INTEGER NOT NULL,
    value        TEXT    CHECK (value IS NULL OR datetime(value) IS NOT NULL),
    updated_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (attribute_id, entity_id)
);
CREATE INDEX ix_eav_varchar_search  ON eav_value_varchar (attribute_id, value);
CREATE INDEX ix_eav_int_search      ON eav_value_int     (attribute_id, value);
CREATE INDEX ix_eav_decimal_search  ON eav_value_decimal (attribute_id, value);
CREATE INDEX ix_eav_datetime_search ON eav_value_datetime(attribute_id, value);
CREATE INDEX ix_eav_varchar_entity  ON eav_value_varchar (entity_id);
CREATE INDEX ix_eav_text_entity     ON eav_value_text    (entity_id);
CREATE INDEX ix_eav_int_entity      ON eav_value_int     (entity_id);
CREATE INDEX ix_eav_decimal_entity  ON eav_value_decimal (entity_id);
CREATE INDEX ix_eav_datetime_entity ON eav_value_datetime(entity_id);

-- Value history (audit of every attribute change)
CREATE TABLE eav_value_history (
    id           INTEGER PRIMARY KEY,
    attribute_id INTEGER NOT NULL REFERENCES eav_attribute(id) ON DELETE CASCADE,
    entity_id    INTEGER NOT NULL,
    old_value    TEXT,
    new_value    TEXT,
    changed_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX ix_eav_history ON eav_value_history(attribute_id, entity_id);

-- ---------------------------------------------------------------------
-- Integrity triggers (rules EAV-02 .. EAV-08, see docs/05_Database_Architecture.md)
-- ---------------------------------------------------------------------

-- EAV-02: a value must be written into the table matching the attribute backend type
CREATE TRIGGER trg_eav_varchar_type BEFORE INSERT ON eav_value_varchar
WHEN (SELECT backend_type FROM eav_attribute WHERE id = NEW.attribute_id) <> 'varchar'
BEGIN SELECT RAISE(ABORT, 'EAV-02: attribute backend type is not varchar'); END;

CREATE TRIGGER trg_eav_text_type BEFORE INSERT ON eav_value_text
WHEN (SELECT backend_type FROM eav_attribute WHERE id = NEW.attribute_id) <> 'text'
BEGIN SELECT RAISE(ABORT, 'EAV-02: attribute backend type is not text'); END;

CREATE TRIGGER trg_eav_int_type BEFORE INSERT ON eav_value_int
WHEN (SELECT backend_type FROM eav_attribute WHERE id = NEW.attribute_id) <> 'int'
BEGIN SELECT RAISE(ABORT, 'EAV-02: attribute backend type is not int'); END;

CREATE TRIGGER trg_eav_decimal_type BEFORE INSERT ON eav_value_decimal
WHEN (SELECT backend_type FROM eav_attribute WHERE id = NEW.attribute_id) <> 'decimal'
BEGIN SELECT RAISE(ABORT, 'EAV-02: attribute backend type is not decimal'); END;

CREATE TRIGGER trg_eav_datetime_type BEFORE INSERT ON eav_value_datetime
WHEN (SELECT backend_type FROM eav_attribute WHERE id = NEW.attribute_id) <> 'datetime'
BEGIN SELECT RAISE(ABORT, 'EAV-02: attribute backend type is not datetime'); END;

-- EAV-03: boolean attributes only accept 0/1
CREATE TRIGGER trg_eav_bool_ins BEFORE INSERT ON eav_value_int
WHEN (SELECT frontend_input FROM eav_attribute WHERE id = NEW.attribute_id) = 'boolean'
     AND NEW.value IS NOT NULL AND NEW.value NOT IN (0, 1)
BEGIN SELECT RAISE(ABORT, 'EAV-03: boolean attribute accepts only 0 or 1'); END;

CREATE TRIGGER trg_eav_bool_upd BEFORE UPDATE OF value ON eav_value_int
WHEN (SELECT frontend_input FROM eav_attribute WHERE id = NEW.attribute_id) = 'boolean'
     AND NEW.value IS NOT NULL AND NEW.value NOT IN (0, 1)
BEGIN SELECT RAISE(ABORT, 'EAV-03: boolean attribute accepts only 0 or 1'); END;

-- EAV-04: a select value must be one of the attribute's own options
CREATE TRIGGER trg_eav_select_ins BEFORE INSERT ON eav_value_int
WHEN (SELECT frontend_input FROM eav_attribute WHERE id = NEW.attribute_id) = 'select'
     AND NEW.value IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM eav_attribute_option o WHERE o.id = NEW.value AND o.attribute_id = NEW.attribute_id)
BEGIN SELECT RAISE(ABORT, 'EAV-04: option does not belong to attribute'); END;

CREATE TRIGGER trg_eav_select_upd BEFORE UPDATE OF value ON eav_value_int
WHEN (SELECT frontend_input FROM eav_attribute WHERE id = NEW.attribute_id) = 'select'
     AND NEW.value IS NOT NULL
     AND NOT EXISTS (SELECT 1 FROM eav_attribute_option o WHERE o.id = NEW.value AND o.attribute_id = NEW.attribute_id)
BEGIN SELECT RAISE(ABORT, 'EAV-04: option does not belong to attribute'); END;

-- EAV-05: numeric range (min_value / max_value) enforced by the database
CREATE TRIGGER trg_eav_int_range BEFORE INSERT ON eav_value_int
WHEN NEW.value IS NOT NULL AND EXISTS (
    SELECT 1 FROM eav_attribute a WHERE a.id = NEW.attribute_id AND a.frontend_input = 'number'
      AND ((a.min_value IS NOT NULL AND NEW.value < a.min_value) OR (a.max_value IS NOT NULL AND NEW.value > a.max_value)))
BEGIN SELECT RAISE(ABORT, 'EAV-05: value outside the allowed range'); END;

CREATE TRIGGER trg_eav_int_range_upd BEFORE UPDATE OF value ON eav_value_int
WHEN NEW.value IS NOT NULL AND EXISTS (
    SELECT 1 FROM eav_attribute a WHERE a.id = NEW.attribute_id AND a.frontend_input = 'number'
      AND ((a.min_value IS NOT NULL AND NEW.value < a.min_value) OR (a.max_value IS NOT NULL AND NEW.value > a.max_value)))
BEGIN SELECT RAISE(ABORT, 'EAV-05: value outside the allowed range'); END;

CREATE TRIGGER trg_eav_decimal_range BEFORE INSERT ON eav_value_decimal
WHEN NEW.value IS NOT NULL AND EXISTS (
    SELECT 1 FROM eav_attribute a WHERE a.id = NEW.attribute_id
      AND ((a.min_value IS NOT NULL AND NEW.value < a.min_value) OR (a.max_value IS NOT NULL AND NEW.value > a.max_value)))
BEGIN SELECT RAISE(ABORT, 'EAV-05: value outside the allowed range'); END;

CREATE TRIGGER trg_eav_decimal_range_upd BEFORE UPDATE OF value ON eav_value_decimal
WHEN NEW.value IS NOT NULL AND EXISTS (
    SELECT 1 FROM eav_attribute a WHERE a.id = NEW.attribute_id
      AND ((a.min_value IS NOT NULL AND NEW.value < a.min_value) OR (a.max_value IS NOT NULL AND NEW.value > a.max_value)))
BEGIN SELECT RAISE(ABORT, 'EAV-05: value outside the allowed range'); END;

-- EAV-06: unique attributes (e.g. asset tag, licence key) cannot repeat
CREATE TRIGGER trg_eav_varchar_unique BEFORE INSERT ON eav_value_varchar
WHEN NEW.value IS NOT NULL
     AND (SELECT is_unique FROM eav_attribute WHERE id = NEW.attribute_id) = 1
     AND EXISTS (SELECT 1 FROM eav_value_varchar v WHERE v.attribute_id = NEW.attribute_id AND v.value = NEW.value AND v.entity_id <> NEW.entity_id)
BEGIN SELECT RAISE(ABORT, 'EAV-06: value must be unique for this attribute'); END;

CREATE TRIGGER trg_eav_varchar_unique_upd BEFORE UPDATE OF value ON eav_value_varchar
WHEN NEW.value IS NOT NULL
     AND (SELECT is_unique FROM eav_attribute WHERE id = NEW.attribute_id) = 1
     AND EXISTS (SELECT 1 FROM eav_value_varchar v WHERE v.attribute_id = NEW.attribute_id AND v.value = NEW.value AND v.entity_id <> NEW.entity_id)
BEGIN SELECT RAISE(ABORT, 'EAV-06: value must be unique for this attribute'); END;

CREATE TRIGGER trg_eav_int_unique BEFORE INSERT ON eav_value_int
WHEN NEW.value IS NOT NULL
     AND (SELECT is_unique FROM eav_attribute WHERE id = NEW.attribute_id) = 1
     AND EXISTS (SELECT 1 FROM eav_value_int v WHERE v.attribute_id = NEW.attribute_id AND v.value = NEW.value AND v.entity_id <> NEW.entity_id)
BEGIN SELECT RAISE(ABORT, 'EAV-06: value must be unique for this attribute'); END;

-- EAV-07: pure EAV values must point at an existing eav_entity of the same type
CREATE TRIGGER trg_eav_entity_exists_varchar BEFORE INSERT ON eav_value_varchar
WHEN (SELECT t.storage FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE a.id = NEW.attribute_id) = 'eav'
     AND NOT EXISTS (SELECT 1 FROM eav_entity e JOIN eav_attribute a ON a.entity_type_id = e.entity_type_id
                     WHERE e.id = NEW.entity_id AND a.id = NEW.attribute_id)
BEGIN SELECT RAISE(ABORT, 'EAV-07: entity does not exist for this entity type'); END;
CREATE TRIGGER trg_eav_entity_exists_text BEFORE INSERT ON eav_value_text
WHEN (SELECT t.storage FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE a.id = NEW.attribute_id) = 'eav'
     AND NOT EXISTS (SELECT 1 FROM eav_entity e JOIN eav_attribute a ON a.entity_type_id = e.entity_type_id
                     WHERE e.id = NEW.entity_id AND a.id = NEW.attribute_id)
BEGIN SELECT RAISE(ABORT, 'EAV-07: entity does not exist for this entity type'); END;
CREATE TRIGGER trg_eav_entity_exists_int BEFORE INSERT ON eav_value_int
WHEN (SELECT t.storage FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE a.id = NEW.attribute_id) = 'eav'
     AND NOT EXISTS (SELECT 1 FROM eav_entity e JOIN eav_attribute a ON a.entity_type_id = e.entity_type_id
                     WHERE e.id = NEW.entity_id AND a.id = NEW.attribute_id)
BEGIN SELECT RAISE(ABORT, 'EAV-07: entity does not exist for this entity type'); END;
CREATE TRIGGER trg_eav_entity_exists_decimal BEFORE INSERT ON eav_value_decimal
WHEN (SELECT t.storage FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE a.id = NEW.attribute_id) = 'eav'
     AND NOT EXISTS (SELECT 1 FROM eav_entity e JOIN eav_attribute a ON a.entity_type_id = e.entity_type_id
                     WHERE e.id = NEW.entity_id AND a.id = NEW.attribute_id)
BEGIN SELECT RAISE(ABORT, 'EAV-07: entity does not exist for this entity type'); END;
CREATE TRIGGER trg_eav_entity_exists_datetime BEFORE INSERT ON eav_value_datetime
WHEN (SELECT t.storage FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE a.id = NEW.attribute_id) = 'eav'
     AND NOT EXISTS (SELECT 1 FROM eav_entity e JOIN eav_attribute a ON a.entity_type_id = e.entity_type_id
                     WHERE e.id = NEW.entity_id AND a.id = NEW.attribute_id)
BEGIN SELECT RAISE(ABORT, 'EAV-07: entity does not exist for this entity type'); END;

-- EAV-08: an attribute's storage type is frozen once data exists (prevents silent data loss)
CREATE TRIGGER trg_eav_attribute_type_frozen BEFORE UPDATE OF backend_type ON eav_attribute
WHEN NEW.backend_type <> OLD.backend_type AND (
       EXISTS (SELECT 1 FROM eav_value_varchar  WHERE attribute_id = OLD.id) OR
       EXISTS (SELECT 1 FROM eav_value_text     WHERE attribute_id = OLD.id) OR
       EXISTS (SELECT 1 FROM eav_value_int      WHERE attribute_id = OLD.id) OR
       EXISTS (SELECT 1 FROM eav_value_decimal  WHERE attribute_id = OLD.id) OR
       EXISTS (SELECT 1 FROM eav_value_datetime WHERE attribute_id = OLD.id))
BEGIN SELECT RAISE(ABORT, 'EAV-08: cannot change the type of an attribute that already has values'); END;

-- History triggers: keep the old value on every update / delete
CREATE TRIGGER trg_eav_hist_varchar AFTER UPDATE OF value ON eav_value_varchar WHEN OLD.value IS NOT NEW.value
BEGIN INSERT INTO eav_value_history(attribute_id, entity_id, old_value, new_value) VALUES (OLD.attribute_id, OLD.entity_id, OLD.value, NEW.value); END;
CREATE TRIGGER trg_eav_hist_text AFTER UPDATE OF value ON eav_value_text WHEN OLD.value IS NOT NEW.value
BEGIN INSERT INTO eav_value_history(attribute_id, entity_id, old_value, new_value) VALUES (OLD.attribute_id, OLD.entity_id, OLD.value, NEW.value); END;
CREATE TRIGGER trg_eav_hist_int AFTER UPDATE OF value ON eav_value_int WHEN OLD.value IS NOT NEW.value
BEGIN INSERT INTO eav_value_history(attribute_id, entity_id, old_value, new_value) VALUES (OLD.attribute_id, OLD.entity_id, OLD.value, NEW.value); END;
CREATE TRIGGER trg_eav_hist_decimal AFTER UPDATE OF value ON eav_value_decimal WHEN OLD.value IS NOT NEW.value
BEGIN INSERT INTO eav_value_history(attribute_id, entity_id, old_value, new_value) VALUES (OLD.attribute_id, OLD.entity_id, OLD.value, NEW.value); END;
CREATE TRIGGER trg_eav_hist_datetime AFTER UPDATE OF value ON eav_value_datetime WHEN OLD.value IS NOT NEW.value
BEGIN INSERT INTO eav_value_history(attribute_id, entity_id, old_value, new_value) VALUES (OLD.attribute_id, OLD.entity_id, OLD.value, NEW.value); END;

-- Deleting a pure-EAV entity removes all of its values
CREATE TRIGGER trg_eav_entity_cleanup AFTER DELETE ON eav_entity
BEGIN
    DELETE FROM eav_value_varchar  WHERE entity_id = OLD.id AND attribute_id IN (SELECT id FROM eav_attribute WHERE entity_type_id = OLD.entity_type_id);
    DELETE FROM eav_value_text     WHERE entity_id = OLD.id AND attribute_id IN (SELECT id FROM eav_attribute WHERE entity_type_id = OLD.entity_type_id);
    DELETE FROM eav_value_int      WHERE entity_id = OLD.id AND attribute_id IN (SELECT id FROM eav_attribute WHERE entity_type_id = OLD.entity_type_id);
    DELETE FROM eav_value_decimal  WHERE entity_id = OLD.id AND attribute_id IN (SELECT id FROM eav_attribute WHERE entity_type_id = OLD.entity_type_id);
    DELETE FROM eav_value_datetime WHERE entity_id = OLD.id AND attribute_id IN (SELECT id FROM eav_attribute WHERE entity_type_id = OLD.entity_type_id);
END;

-- Unified read view: every attribute value of every entity as text (reporting / search / export)
CREATE VIEW v_eav_value AS
SELECT t.code AS entity_type, v.entity_id, a.id AS attribute_id, a.code AS attribute_code, a.label, a.frontend_input, v.value AS value_text
  FROM eav_value_varchar v JOIN eav_attribute a ON a.id = v.attribute_id JOIN eav_entity_type t ON t.id = a.entity_type_id
UNION ALL
SELECT t.code, v.entity_id, a.id, a.code, a.label, a.frontend_input, v.value
  FROM eav_value_text v JOIN eav_attribute a ON a.id = v.attribute_id JOIN eav_entity_type t ON t.id = a.entity_type_id
UNION ALL
SELECT t.code, v.entity_id, a.id, a.code, a.label, a.frontend_input,
       CASE a.frontend_input
            WHEN 'boolean' THEN CASE v.value WHEN 1 THEN 'Yes' WHEN 0 THEN 'No' END
            WHEN 'select'  THEN (SELECT o.label FROM eav_attribute_option o WHERE o.id = v.value)
            ELSE CAST(v.value AS TEXT) END
  FROM eav_value_int v JOIN eav_attribute a ON a.id = v.attribute_id JOIN eav_entity_type t ON t.id = a.entity_type_id
UNION ALL
SELECT t.code, v.entity_id, a.id, a.code, a.label, a.frontend_input, CAST(v.value AS TEXT)
  FROM eav_value_decimal v JOIN eav_attribute a ON a.id = v.attribute_id JOIN eav_entity_type t ON t.id = a.entity_type_id
UNION ALL
SELECT t.code, v.entity_id, a.id, a.code, a.label, a.frontend_input, v.value
  FROM eav_value_datetime v JOIN eav_attribute a ON a.id = v.attribute_id JOIN eav_entity_type t ON t.id = a.entity_type_id;

-- System entity types (hybrid: base table + EAV extension)
INSERT INTO eav_entity_type (code, name, storage, base_table, description, is_system) VALUES
 ('room',      'Room / Laboratory',     'table', 'room',                  'Classrooms, labs, halls',                  1),
 ('resource',  'Resource',              'table', 'resource',              'Equipment, software licences, ...',       1),
 ('student',   'Student',               'table', 'student',               'Student academic record',                 1),
 ('admission', 'Admission Application', 'table', 'admission_application', 'Applicant data varies by program',        1),
 ('course',    'Course',                'table', 'course',                'Course catalogue entry',                  1),
 ('assessment','Assessment',            'table', 'assessment',            'Assignments, quizzes, exams',             1),
 ('staff',     'Staff Member',          'table', 'staff',                 'Professors, TAs, administrative staff',   1),
 ('event',     'Event',                 'table', 'event',                 'University events and deadlines',         1);
