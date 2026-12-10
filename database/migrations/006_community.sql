-- =====================================================================
-- Migration 006 - Community module (Sprint 4)
--   * Parent-to-teacher communication (guardian links, secure conversations)
--   * Student-to-staff communication (messages, meeting requests, Q&A forum)
--   * Announcements & events (targeted announcements, events, deadlines, RSVP)
-- =====================================================================

-- Change anticipation: M:N so a parent can have several children and a
-- child several guardians.
CREATE TABLE guardian_link (
    parent_user_id INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
    student_id     INTEGER NOT NULL REFERENCES student(id)  ON DELETE CASCADE,
    relationship   TEXT    NOT NULL DEFAULT 'parent' CHECK (relationship IN ('parent', 'guardian', 'sponsor')),
    is_verified    INTEGER NOT NULL DEFAULT 0 CHECK (is_verified IN (0, 1)),
    PRIMARY KEY (parent_user_id, student_id)
);

CREATE TABLE conversation (
    id         INTEGER PRIMARY KEY,
    subject    TEXT    NOT NULL,
    kind       TEXT    NOT NULL CHECK (kind IN ('parent_teacher', 'student_staff', 'general')),
    student_id INTEGER REFERENCES student(id) ON DELETE SET NULL,   -- context child for parent_teacher
    created_by INTEGER NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    created_at TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK (kind <> 'parent_teacher' OR student_id IS NOT NULL)       -- BR-60
);

CREATE TABLE conversation_participant (
    conversation_id INTEGER NOT NULL REFERENCES conversation(id) ON DELETE CASCADE,
    user_id         INTEGER NOT NULL REFERENCES app_user(id)     ON DELETE CASCADE,
    last_read_at    TEXT,
    PRIMARY KEY (conversation_id, user_id)
);

CREATE TABLE message (
    id              INTEGER PRIMARY KEY,
    conversation_id INTEGER NOT NULL REFERENCES conversation(id) ON DELETE CASCADE,
    sender_id       INTEGER NOT NULL REFERENCES app_user(id)     ON DELETE RESTRICT,
    body            TEXT    NOT NULL CHECK (length(trim(body)) > 0),
    sent_at         TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX ix_message_conv ON message(conversation_id, sent_at);

-- BR-61: only participants may post into a conversation (secure portal)
CREATE TRIGGER trg_message_participant BEFORE INSERT ON message
WHEN NOT EXISTS (SELECT 1 FROM conversation_participant
                  WHERE conversation_id = NEW.conversation_id AND user_id = NEW.sender_id)
BEGIN SELECT RAISE(ABORT, 'BR-61: sender is not a participant of this conversation'); END;

-- BR-62: a parent may only open a parent-teacher conversation about their own (verified) child
CREATE TRIGGER trg_conversation_parent_child BEFORE INSERT ON conversation
WHEN NEW.kind = 'parent_teacher'
     AND EXISTS (SELECT 1 FROM user_role ur JOIN role r ON r.id = ur.role_id WHERE ur.user_id = NEW.created_by AND r.code = 'parent')
     AND NOT EXISTS (SELECT 1 FROM guardian_link g WHERE g.parent_user_id = NEW.created_by
                       AND g.student_id = NEW.student_id AND g.is_verified = 1)
BEGIN SELECT RAISE(ABORT, 'BR-62: parent is not a verified guardian of this student'); END;

CREATE TABLE meeting_request (
    id               INTEGER PRIMARY KEY,
    student_user_id  INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
    staff_user_id    INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
    topic            TEXT    NOT NULL,
    requested_start  TEXT    NOT NULL CHECK (datetime(requested_start) IS NOT NULL),
    duration_minutes INTEGER NOT NULL DEFAULT 30 CHECK (duration_minutes BETWEEN 10 AND 180),
    mode             TEXT    NOT NULL DEFAULT 'in_person' CHECK (mode IN ('in_person', 'online')),
    status           TEXT    NOT NULL DEFAULT 'requested' CHECK (status IN ('requested', 'confirmed', 'declined', 'cancelled', 'completed')),
    response_note    TEXT,
    created_at       TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK (student_user_id <> staff_user_id)
);

CREATE TABLE forum_thread (
    id          INTEGER PRIMARY KEY,
    course_id   INTEGER REFERENCES course(id) ON DELETE SET NULL,  -- NULL = general academic guidance
    title       TEXT    NOT NULL,
    author_id   INTEGER NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    is_resolved INTEGER NOT NULL DEFAULT 0 CHECK (is_resolved IN (0, 1)),
    created_at  TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE forum_post (
    id         INTEGER PRIMARY KEY,
    thread_id  INTEGER NOT NULL REFERENCES forum_thread(id) ON DELETE CASCADE,
    author_id  INTEGER NOT NULL REFERENCES app_user(id)     ON DELETE RESTRICT,
    body       TEXT    NOT NULL CHECK (length(trim(body)) > 0),
    is_answer  INTEGER NOT NULL DEFAULT 0 CHECK (is_answer IN (0, 1)),
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);
-- BR-63: marking an answer resolves the thread
CREATE TRIGGER trg_forum_answer_resolves AFTER UPDATE OF is_answer ON forum_post
WHEN NEW.is_answer = 1
BEGIN UPDATE forum_thread SET is_resolved = 1 WHERE id = NEW.thread_id; END;

-- ---------------------------------------------------------------------
-- Announcements & events
-- ---------------------------------------------------------------------
CREATE TABLE announcement (
    id            INTEGER PRIMARY KEY,
    title         TEXT    NOT NULL,
    body          TEXT    NOT NULL,
    author_id     INTEGER NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    audience_role TEXT    REFERENCES role(code) ON DELETE RESTRICT,      -- NULL = everyone
    department_id INTEGER REFERENCES department(id)     ON DELETE CASCADE,
    section_id    INTEGER REFERENCES course_section(id) ON DELETE CASCADE,
    priority      TEXT    NOT NULL DEFAULT 'normal' CHECK (priority IN ('normal', 'important', 'urgent')),
    is_pinned     INTEGER NOT NULL DEFAULT 0 CHECK (is_pinned IN (0, 1)),
    publish_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    expires_at    TEXT,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK (expires_at IS NULL OR expires_at > publish_at)                 -- BR-64
);

CREATE TABLE event (
    id           INTEGER PRIMARY KEY,
    title        TEXT    NOT NULL,
    description  TEXT,
    category_id  INTEGER NOT NULL REFERENCES lookup(id) ON DELETE RESTRICT,   -- lookup.category = 'event_category'
    location     TEXT,
    room_id      INTEGER REFERENCES room(id) ON DELETE SET NULL,
    booking_id   INTEGER REFERENCES booking(id) ON DELETE SET NULL,
    start_at     TEXT    NOT NULL CHECK (datetime(start_at) IS NOT NULL),
    end_at       TEXT    CHECK (end_at IS NULL OR datetime(end_at) IS NOT NULL),
    is_deadline  INTEGER NOT NULL DEFAULT 0 CHECK (is_deadline IN (0, 1)),
    capacity     INTEGER CHECK (capacity IS NULL OR capacity > 0),
    organizer_id INTEGER NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    CHECK (end_at IS NULL OR end_at >= start_at)                          -- BR-65
);

CREATE TABLE event_rsvp (
    event_id   INTEGER NOT NULL REFERENCES event(id)    ON DELETE CASCADE,
    user_id    INTEGER NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
    status     TEXT    NOT NULL DEFAULT 'going' CHECK (status IN ('going', 'interested', 'not_going')),
    created_at TEXT    NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (event_id, user_id)
);
-- BR-66: an event cannot have more "going" RSVPs than its capacity
CREATE TRIGGER trg_rsvp_capacity BEFORE INSERT ON event_rsvp
WHEN NEW.status = 'going'
     AND (SELECT capacity FROM event WHERE id = NEW.event_id) IS NOT NULL
     AND (SELECT COUNT(*) FROM event_rsvp WHERE event_id = NEW.event_id AND status = 'going')
         >= (SELECT capacity FROM event WHERE id = NEW.event_id)
BEGIN SELECT RAISE(ABORT, 'BR-66: event is full'); END;

CREATE TRIGGER trg_event_eav_cleanup AFTER DELETE ON event BEGIN
    DELETE FROM eav_value_varchar  WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'event');
    DELETE FROM eav_value_text     WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'event');
    DELETE FROM eav_value_int      WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'event');
    DELETE FROM eav_value_decimal  WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'event');
    DELETE FROM eav_value_datetime WHERE entity_id = OLD.id AND attribute_id IN (SELECT a.id FROM eav_attribute a JOIN eav_entity_type t ON t.id = a.entity_type_id WHERE t.code = 'event');
END;

INSERT INTO lookup (category, code, label, sort_order) VALUES
 ('event_category', 'academic', 'Academic', 1),
 ('event_category', 'deadline', 'Deadline', 2),
 ('event_category', 'social',   'Social',   3),
 ('event_category', 'sports',   'Sports',   4),
 ('event_category', 'career',   'Career',   5);
