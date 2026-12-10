-- =====================================================================
-- Migration 001 - Core platform (Sprint 0)
-- Users, roles, departments, generic lookups, audit log, notifications.
-- Change anticipation:
--   * Roles are rows, not columns/enums -> new roles need no schema change.
--   * A user may hold many roles (user_role M:N) -> a professor can also be a parent.
--   * "Type" style values live in the generic `lookup` table so that the
--     business can add room types, resource types, ... from the admin UI.
--   * Soft delete (deleted_at) keeps history and referential integrity.
-- =====================================================================

CREATE TABLE role (
    id          INTEGER PRIMARY KEY,
    code        TEXT    NOT NULL UNIQUE CHECK (code = lower(code) AND length(code) BETWEEN 2 AND 30),
    name        TEXT    NOT NULL,
    description TEXT
);

CREATE TABLE department (
    id        INTEGER PRIMARY KEY,
    code      TEXT    NOT NULL UNIQUE CHECK (length(code) BETWEEN 2 AND 10),
    name      TEXT    NOT NULL UNIQUE,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE app_user (
    id            INTEGER PRIMARY KEY,
    username      TEXT    NOT NULL UNIQUE CHECK (length(username) >= 3),   -- BR-01
    password_hash TEXT    NOT NULL,
    full_name     TEXT    NOT NULL CHECK (length(trim(full_name)) > 0),
    email         TEXT    NOT NULL UNIQUE CHECK (email LIKE '%_@_%._%'),  -- BR-01
    phone         TEXT,
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    deleted_at    TEXT
);

CREATE TABLE user_role (
    user_id INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
    role_id INTEGER NOT NULL REFERENCES role(id)     ON DELETE RESTRICT,
    PRIMARY KEY (user_id, role_id)                                   -- BR-03
);

-- Generic, admin-extensible code list (room_type, resource_type, staff_type,
-- booking_purpose, event_category, publication_type, ...).
CREATE TABLE lookup (
    id         INTEGER PRIMARY KEY,
    category   TEXT    NOT NULL,
    code       TEXT    NOT NULL,
    label      TEXT    NOT NULL,
    sort_order INTEGER NOT NULL DEFAULT 0,
    is_active  INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    UNIQUE (category, code)
);

CREATE TABLE audit_log (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER REFERENCES app_user(id) ON DELETE SET NULL,
    action      TEXT    NOT NULL,
    entity_type TEXT    NOT NULL,
    entity_id   INTEGER,
    details     TEXT,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX ix_audit_entity ON audit_log(entity_type, entity_id);

CREATE TABLE notification (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
    title      TEXT    NOT NULL,
    link       TEXT,
    is_read    INTEGER NOT NULL DEFAULT 0 CHECK (is_read IN (0, 1)),
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX ix_notification_user ON notification(user_id, is_read);

-- Rule BR-02: a soft-deleted user can never be active.
CREATE TRIGGER trg_user_soft_delete
AFTER UPDATE OF deleted_at ON app_user
FOR EACH ROW WHEN NEW.deleted_at IS NOT NULL
BEGIN
    UPDATE app_user SET is_active = 0 WHERE id = NEW.id;
END;
