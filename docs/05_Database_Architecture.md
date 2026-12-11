# Database Architecture & Change Anticipation

This document describes the UMS database: its structure, every rule it enforces, and how it was designed to absorb change. The schema lives in `database/migrations/` (7 versioned migrations). In total it has **65 tables, 1 view, 57 triggers, 143 CHECK constraints and 107 foreign keys**. The Admin > *Schema & migrations* page shows the live inventory.

Contents:
1. [Design principles](#1-design-principles)
2. [Logical model (ER diagrams)](#2-logical-model)
3. [Table catalogue](#3-table-catalogue)
4. [Normalisation](#4-normalisation)
5. [Integrity rules: all rules and where they are enforced](#5-integrity-rules)
6. [Change anticipation in the database](#6-change-anticipation-in-the-database)
7. [Migration strategy](#7-migration-strategy)
8. [Performance, security and operations](#8-performance-security-and-operations)

---

## 1. Design principles

| # | Principle | Why | Where |
|---|---|---|---|
| P1 | **Rules live in the database.** Every business rule that protects data is a constraint or trigger, not only UI code. | Data stays correct whatever writes it: UI, API, CSV import, a future mobile app. | §5 |
| P2 | **Stable core, volatile edges.** Attributes that are certain go into relational columns. Attributes that vary by department or over time go into EAV. | Gives typed, fast relational data plus unlimited extensibility. | §6, [06_EAV_Model.md](06_EAV_Model.md) |
| P3 | **Codes are data.** Room/resource/staff types, categories, the grading scale, leave policy and roles are stored as rows. | New values need no deployment. | `lookup`, `grade_scale`, `leave_type`, `role` |
| P4 | **Relationships are M:N whenever reality can be M:N.** Examples: user↔role, parent↔student, program↔course, section↔TA. | Avoids the most expensive kind of change: turning 1:N into M:N. | `user_role`, `guardian_link`, `program_course`, `section_ta` |
| P5 | **Derived values are computed by the DB.** Generated columns: `net` pay, leave `days`, review `overall_score`. | Values can never be inconsistent. | `payroll_record`, `leave_request`, `performance_review` |
| P6 | **History is kept.** Soft delete, audit log, EAV value history, status workflows instead of deletes. | Traceability and safe undo. | `deleted_at`, `audit_log`, `eav_value_history` |
| P7 | **Append-only, versioned migrations.** | Every environment can be upgraded safely, sprint by sprint. | `schema_migration`, §7 |

---

## 2. Logical model

The diagrams use Mermaid and render on GitHub. For readability only the key columns are shown.

### 2.1 Core platform & EAV

```mermaid
erDiagram
    app_user ||--o{ user_role : has
    role ||--o{ user_role : grants
    app_user ||--o{ notification : receives
    app_user ||--o{ audit_log : performs
    eav_entity_type ||--o{ eav_attribute : defines
    eav_entity_type ||--o{ eav_attribute_group : groups
    eav_attribute_group ||--o{ eav_attribute : contains
    eav_attribute ||--o{ eav_attribute_option : "select options"
    eav_entity_type ||--o{ eav_entity : "pure-EAV instances"
    eav_attribute ||--o{ eav_value_varchar : stores
    eav_attribute ||--o{ eav_value_text : stores
    eav_attribute ||--o{ eav_value_int : stores
    eav_attribute ||--o{ eav_value_decimal : stores
    eav_attribute ||--o{ eav_value_datetime : stores
    eav_attribute ||--o{ eav_value_history : audits
    app_user { int id PK  text username UK  text email UK  int is_active  text deleted_at }
    role { int id PK  text code UK }
    lookup { int id PK  text category  text code  text label }
    eav_entity_type { int id PK  text code UK  text storage "table|eav"  text base_table }
    eav_attribute { int id PK  int entity_type_id FK  text code  text backend_type  text frontend_input  int is_required  int is_unique  real min_value  real max_value  text validation_regex }
    eav_value_int { int id PK  int attribute_id FK  int entity_id  int value }
```

### 2.2 Facilities

```mermaid
erDiagram
    building ||--o{ room : contains
    lookup ||--o{ room : "room_type"
    department ||--o{ room : owns
    room ||--o{ booking : "is booked by"
    app_user ||--o{ booking : requests
    room ||--o{ maintenance_request : has
    department ||--o{ program : offers
    program ||--o{ student : enrols
    app_user ||--|| student : "is"
    program ||--o{ admission_application : "applied to"
    admission_application |o--o| student : "becomes"
    student ||--o{ transcript_request : requests
    lookup ||--o{ resource : "resource_type"
    resource ||--o{ resource_allocation : "allocated in"
    department ||--o{ resource_allocation : receives
    app_user ||--o{ resource_allocation : holds
    room { int id PK  text code UK  int capacity "CHECK >0"  int is_active }
    booking { int id PK  int room_id FK  text start_at  text end_at  int attendees  text status }
    resource { int id PK  text code UK  int total_quantity }
    resource_allocation { int id PK  text target_type  int department_id FK  int user_id FK  int quantity  text returned_at }
```

### 2.3 Curriculum

```mermaid
erDiagram
    department ||--o{ course : offers
    program ||--o{ program_course : structures
    course ||--o{ program_course : "core/elective in"
    course ||--o{ course_prerequisite : requires
    course ||--o{ course_section : "taught as"
    term ||--o{ course_section : schedules
    staff ||--o{ course_section : teaches
    room ||--o{ course_section : hosts
    course_section ||--o{ section_ta : "assisted by"
    staff ||--o{ section_ta : assists
    student ||--o{ enrollment : takes
    course_section ||--o{ enrollment : contains
    course_section ||--o| lms_integration : "linked to"
    course_section ||--o{ learning_content : publishes
    course_section ||--o{ assessment : evaluates
    assessment ||--o{ quiz_question : has
    quiz_question ||--o{ quiz_option : offers
    assessment ||--o{ submission : receives
    student ||--o{ submission : makes
    submission ||--o{ quiz_answer : contains
    program_course { int program_id PK  int course_id PK  text course_kind "core|elective" }
    enrollment { int id PK  int student_id FK  int section_id FK  text status  real final_percent  text letter_grade }
    assessment { int id PK  int section_id FK  real max_score  real weight_percent  int is_published  int grades_released }
    grade_scale { text letter UK  real min_percent  real max_percent  real grade_points }
```

### 2.4 Staff

```mermaid
erDiagram
    app_user ||--|| staff : "is"
    lookup ||--o{ staff : "staff_type"
    staff ||--o{ office_hour : publishes
    staff ||--o{ ta_duty : performs
    course_section ||--o{ ta_duty : requires
    staff ||--o{ performance_review : "is reviewed"
    staff ||--o{ research_publication : authors
    staff ||--o{ professional_development : attends
    staff ||--o{ payroll_record : "is paid"
    leave_type ||--o{ leave_request : "type of"
    staff ||--o{ leave_request : requests
    staff ||--o{ staff_benefit : enrols
    benefit ||--o{ staff_benefit : "taken by"
    payroll_record { int id PK  int staff_id FK  text period  real gross  real allowances  real deductions  real net "GENERATED" }
    leave_request { int id PK  int staff_id FK  text start_date  text end_date  int days "GENERATED"  text status }
    performance_review { int id PK  int staff_id FK  text period  int teaching_score  real overall_score "GENERATED" }
```

### 2.5 Community

```mermaid
erDiagram
    app_user ||--o{ guardian_link : "is parent in"
    student ||--o{ guardian_link : "has guardian"
    conversation ||--o{ conversation_participant : includes
    app_user ||--o{ conversation_participant : joins
    conversation ||--o{ message : contains
    student |o--o{ conversation : "about (parent-teacher)"
    app_user ||--o{ meeting_request : "requests / receives"
    course |o--o{ forum_thread : "topic of"
    forum_thread ||--o{ forum_post : contains
    role |o--o{ announcement : "audience"
    department |o--o{ announcement : "audience"
    course_section |o--o{ announcement : "audience"
    lookup ||--o{ event : "event_category"
    room |o--o{ event : hosts
    event ||--o{ event_rsvp : receives
    guardian_link { int parent_user_id PK  int student_id PK  text relationship  int is_verified }
    announcement { int id PK  text audience_role FK  int department_id FK  int section_id FK  text priority  text publish_at  text expires_at }
```

---

## 3. Table catalogue

| Module | Table | Purpose |
|---|---|---|
| Core | `app_user`, `role`, `user_role` | Accounts, roles, M:N role assignment |
| Core | `department`, `lookup` | Organisation units; admin-extensible code lists |
| Core | `audit_log`, `notification`, `schema_migration` | Traceability, in-app notifications, migration history |
| EAV | `eav_entity_type`, `eav_attribute_group`, `eav_attribute`, `eav_attribute_option` | Metadata (what can be stored) |
| EAV | `eav_entity` | Instances of pure-EAV types |
| EAV | `eav_value_varchar/text/int/decimal/datetime` | Typed values (one row per attribute×entity) |
| EAV | `eav_value_history`, view `v_eav_value` | Value audit trail; unified read/report view |
| Facilities | `building`, `room`, `booking`, `maintenance_request` | Classroom & lab management |
| Facilities | `program`, `student`, `admission_application`, `transcript_request` | Administrative office automation |
| Facilities | `resource`, `resource_allocation` | Resource allocation |
| Curriculum | `term`, `course`, `program_course`, `course_prerequisite`, `course_section`, `section_ta`, `enrollment`, `grade_scale` | Core & elective subject management |
| Curriculum | `lms_integration`, `learning_content` | Technology integration |
| Curriculum | `assessment`, `quiz_question`, `quiz_option`, `submission`, `quiz_answer` | Assessment & evaluation |
| Staff | `staff`, `office_hour`, `ta_duty` | Professor & TA management |
| Staff | `performance_review`, `research_publication`, `professional_development` | Performance tracking |
| Staff | `payroll_record`, `leave_type`, `leave_request`, `benefit`, `staff_benefit` | Payroll & HR integration |
| Community | `guardian_link`, `conversation`, `conversation_participant`, `message` | Parent-to-teacher & secure messaging |
| Community | `meeting_request`, `forum_thread`, `forum_post` | Student-to-staff communication |
| Community | `announcement`, `event`, `event_rsvp` | Announcements & events |

---

## 4. Normalisation

The relational part of the schema is in **Boyce-Codd Normal Form (BCNF)**.

| Normal form | How it is satisfied | Example |
|---|---|---|
| **1NF**: atomic values, no repeating groups | No lists in columns. Multi-valued facts get their own table. | Roles → `user_role`; TAs → `section_ta`; quiz options → `quiz_option`; prerequisites → `course_prerequisite` |
| **2NF**: no partial dependency on a composite key | Every attribute of a composite-key table depends on the **whole** key. | `program_course(program_id, course_id)`: `course_kind` depends on the pair, because the same course is *core* for CS and *elective* for BBA. It is therefore not a column of `course`. |
| **3NF**: no transitive dependency | Descriptive data is stored once and referenced by FK. | `room.building_id` instead of a building name; a student's department is reached via `program`, not copied into `student` |
| **BCNF**: every determinant is a candidate key | Natural keys are declared `UNIQUE` (`room.code`, `course.code`, `student.student_number`, `staff.employee_number`, `(course_id, term_id, section_code)`, `(staff_id, period)`). | |

**Controlled exceptions, all documented:**
- **Generated columns** (`payroll_record.net`, `leave_request.days`, `performance_review.overall_score`) are derived values. Because the DB computes them (`GENERATED ALWAYS … STORED`), they can never disagree with their inputs.
- **`enrollment.final_percent` / `letter_grade`** are a *snapshot* taken when the instructor finalises grades. This is an official record that must not change if the grading scale changes later.
- **EAV tables** are a deliberate meta-model, not a normalisation violation. Each typed value table is itself in BCNF, with key `(attribute_id, entity_id)`.

---

## 5. Integrity rules

### 5.1 Entity integrity
Every table has a primary key: a surrogate `INTEGER PRIMARY KEY`, or a composite natural key for pure association tables (`user_role`, `program_course`, `section_ta`, `guardian_link`, `event_rsvp`, `conversation_participant`, `staff_benefit`, `quiz_answer`). Natural identifiers also carry `UNIQUE` constraints.

### 5.2 Referential integrity
`PRAGMA foreign_keys = ON` is set on every connection (`app/db.py::connect`). Each of the 107 foreign keys uses a deliberate `ON DELETE` policy:

| Policy | Used when | Examples |
|---|---|---|
| `CASCADE` | The child has no meaning without its parent | `booking → room`, `submission → assessment`, `message → conversation`, `office_hour → staff`, `eav_value_* → eav_attribute` |
| `RESTRICT` | Deleting the parent would destroy history | `room → building`, `enrollment → course_section`, `resource_allocation → resource`, any `→ lookup` |
| `SET NULL` | The link is optional or descriptive | `course_section.instructor_id`, `maintenance_request.assigned_to`, `event.room_id` |

Polymorphic EAV references (`entity_id` → base table) cannot be declared as foreign keys. They are protected by triggers instead: EAV-07 for pure EAV, and `trg_<table>_eav_cleanup` for hybrid types, which delete orphan values when a room, resource, course, staff member or event is deleted.

### 5.3 Domain integrity
- 143 `CHECK` constraints cover status workflows (`status IN (…)`), ranges (scores 1–5, credits 1–12, GPA 0–4), formats (`email LIKE`, `period GLOB 'YYYY-MM'`) and valid dates (`date(x) IS NOT NULL`).
- Boolean flags are restricted to `IN (0,1)`.
- Code values are restricted by `CHECK` (fixed, code-coupled workflows) or by FK to `lookup` (business-extensible categories).

### 5.4 Business rules: complete list

Mechanisms: **U** = UNIQUE / PK, **C** = CHECK, **F** = foreign key, **T** = trigger, **G** = generated column, **A** = application layer (access control). Every rule is covered by an automated test.

| Rule | Description | Mechanism | Object | Test |
|---|---|---|---|---|
| BR-01 | Usernames and e-mails are unique; username ≥ 3 chars; e-mail format | U, C | `app_user` | smoke/login |
| BR-02 | A soft-deleted user is always inactive | T | `trg_user_soft_delete` | test_br02_soft_deleted_user_is_inactive |
| BR-03 | A user can hold several roles, each at most once | U (PK) | `user_role` | test_eav_admin_ui… |
| BR-10 | Room capacity > 0 | C | `room` | test_declarative_rules |
| BR-11 | Booking end after start | C | `booking` | test_br11_br13_br14 |
| BR-12 | No overlapping active bookings in the same room | T (insert+update) | `trg_booking_no_overlap_*` | test_br12, test_room_booking_flow |
| BR-13 | Attendees ≤ room capacity | T | `trg_booking_capacity` | test_br11_br13_br14 |
| BR-14 | Inactive rooms cannot be booked | T | `trg_booking_active_room` | test_br11_br13_br14 |
| BR-15 | `resolved_at` set **iff** maintenance is resolved/closed | C | `maintenance_request` | test_maintenance_flow |
| BR-16 | Only accepted applications link to a student | C | `admission_application` | test_admission_to_student_flow |
| BR-17 | One open application per e-mail and program | U (partial index) | `ux_admission_open` | test_declarative_rules |
| BR-18 | Allocation has exactly one target matching `target_type` | C | `resource_allocation` | test_br19_br20 |
| BR-19 | Active allocations ≤ resource stock | T | `trg_allocation_stock` | test_br19_br20, test_resource_allocation_flow |
| BR-20 | Stock cannot drop below allocated units | T | `trg_resource_stock_floor` | test_br19_br20 |
| BR-30 | Only one current term | U (partial index) | `ux_term_current` | test_declarative_rules |
| BR-31 | Course credits 1–12; course code unique | C, U | `course` | test_declarative_rules |
| BR-32 | A course is not its own prerequisite | C | `course_prerequisite` | test_declarative_rules |
| BR-33 | A student enrols in a section at most once | U | `enrollment` | test_br34_br36 |
| BR-34 | A section cannot be over-enrolled | T | `trg_enrollment_capacity` | test_br34_br36 |
| BR-35 | Only active students can enrol | T | `trg_enrollment_active_student` | test_br34_br36 |
| BR-36 | Prerequisites must be passed before enrolling | T | `trg_enrollment_prerequisites` | test_br34_br36, test_core_elective_selection |
| BR-37 | Learning content needs a URL or a body | C | `learning_content` | test_declarative_rules |
| BR-38 | Assessment weights per section ≤ 100% | T (insert+update) | `trg_assessment_weight_*` | test_br38_br40_br41 |
| BR-39 | One submission per student per assessment | U | `submission` | quiz flow |
| BR-40 | Score ≤ max score, ≥ 0 | C, T | `trg_submission_score_*` | test_br38…, test_assessment_quiz_grading_flow |
| BR-41 | Only enrolled students submit | T | `trg_submission_enrolled` | test_br38_br40_br41 |
| BR-50 | Office hours: day 0–6, end after start | C | `office_hour` | test_declarative_rules |
| BR-51 | TA duties only for TAs of that section | T | `trg_ta_duty_assigned` | test_ta_duties |
| BR-52 | One performance review per staff per period | U | `performance_review` | test_declarative_rules |
| BR-53 | Nobody reviews themselves | T | `trg_review_not_self` | test_staff_rules |
| BR-54 | One payroll record per staff per month | U | `payroll_record` | test_staff_rules |
| BR-55 | Deductions ≤ gross + allowances; net computed | C, G | `payroll_record` | test_payroll_leave_benefits |
| BR-56 | Leave end ≥ start; days computed | C, G | `leave_request` | test_staff_rules |
| BR-57 | No overlapping active leave | T | `trg_leave_overlap` | test_staff_rules |
| BR-58 | Approved leave per type and year ≤ entitlement | T | `trg_leave_balance` | test_staff_rules |
| BR-60 | Parent-teacher conversations name the child | C | `conversation` | test_declarative_rules |
| BR-61 | Only participants can post in a conversation | T (+A for reading) | `trg_message_participant` | test_community_rules, test_parent_teacher_communication |
| BR-62 | Parents only open conversations about their verified children | T (+A) | `trg_conversation_parent_child` | test_community_rules |
| BR-63 | Accepting an answer resolves the thread | T | `trg_forum_answer_resolves` | test_student_staff_meeting_and_forum |
| BR-64 | Announcement expires after it is published | C | `announcement` | test_declarative_rules |
| BR-65 | Event end ≥ start | C | `event` | test_declarative_rules |
| BR-66 | RSVPs "going" ≤ event capacity | T | `trg_rsvp_capacity` | test_community_rules, test_targeted_announcements_and_events |
| SEC | Grades, transcripts, payslips and messages are visible only to authorised users | A | `services.can_view_student`, route checks | test_grades_are_private, test_student_records_permissions |

### 5.5 EAV integrity rules
These are covered in detail in [06_EAV_Model.md](06_EAV_Model.md#4-integrity-rules):
- **EAV-01**: widget ↔ storage compatibility
- **EAV-02**: value stored in the table matching its type
- **EAV-03**: booleans are 0/1
- **EAV-04**: a select option belongs to its attribute
- **EAV-05**: min/max range
- **EAV-06**: unique attributes
- **EAV-07**: a pure-EAV value needs an existing entity
- **EAV-08**: a type is frozen once values exist

---

## 6. Change anticipation in the database

At design time we listed the changes most likely to arrive, then chose the structure that makes each one cheap. The table shows what each change costs in this design compared with a naive schema.

| Anticipated change | Naive design would need | Our design | Cost in UMS |
|---|---|---|---|
| New attribute on an entity (room smart board, ORCID, licence key…) | `ALTER TABLE` + code + forms + release | Hybrid EAV attribute | **Data only**: Admin > EAV designer (CR-01…CR-07) |
| Brand-new business object (student clubs, inspections) | New table + CRUD code | Pure-EAV entity type with generic screens | **Data only** (CR-08) |
| New category value (room type *Studio*, resource type *Vehicle*) | Enum change / code change | `lookup` row | **Data only** (CR-09) |
| New role (alumni, auditor) | Column or enum change | `role` row + `user_role` | Data only |
| A person with several roles (professor who is also a parent) | Redesign the user table | M:N `user_role` from day 1 | None |
| Parent with several children, child with two guardians | Redesign 1:N → M:N | `guardian_link` M:N | None |
| Same course is core in one program and elective in another | Duplicate courses | `program_course.course_kind` | None |
| Grading-scale reform | Code change and recalculation | `grade_scale` table + finalised snapshot in `enrollment` | Data only |
| Leave policy changes (days per type) | Code change | `leave_type.annual_days` | Data only |
| Online/hybrid teaching | Schema change | `course_section.delivery_mode` + `lms_integration` | None |
| Another LMS provider | Code + schema | provider value + stable JSON feed | 1-line CHECK change via migration |
| HR system replaces CSV with an API | Rewrite payroll | `payroll_record.source`; import isolated | New adapter only |
| E-mail/SMS notifications | New tables | `notification` acts as an outbox | Consumer only |
| Need to know old values (audit) | Add history later (data lost) | `eav_value_history`, `audit_log`, soft delete | None |
| Schema changes during the project | Manual scripts, drift | Versioned migrations | One new file per change |

**Evidence.** Migration `007_change_requests.sql` delivers nine stakeholder change requests (CR-01 to CR-09, see [04_Change_Anticipation.md](04_Change_Anticipation.md)). It is made entirely of `INSERT` statements: **no `CREATE` or `ALTER`**. The test `test_lookup_driven_types_can_grow_without_ddl` and `test_define_attribute_at_runtime_without_ddl` check that the number of tables does not change.

**Where we deliberately chose relational columns over EAV.** Columns that take part in business rules (capacity, dates, scores, quantities, statuses) stay relational, so that triggers and CHECKs can protect them and queries stay fast. EAV is used for *descriptive*, *volatile* or *department-specific* data.

---

## 7. Migration strategy

1. Migrations are numbered SQL files (`NNN_description.sql`). `app/db.py::migrate()` applies pending files in order, each inside a transaction, and records each in `schema_migration`.
2. A migration that has been applied is **never edited**. Every change is a new file (append-only), so all environments converge.
3. One migration per sprint/module keeps reviews small:

| File | Sprint | Content |
|---|---|---|
| 001_core.sql | 0 | users, roles, departments, lookup, audit, notifications |
| 002_eav.sql | 0 | EAV metadata, typed values, 30+ integrity/history triggers, `v_eav_value`, system entity types |
| 003_facilities.sql | 1 | rooms, bookings, maintenance, programs, students, admissions, transcripts, resources |
| 004_curriculum.sql | 2 | staff (base), terms, courses, programs↔courses, sections, enrolment, grade scale, LMS, assessments |
| 005_staff.sql | 3 | office hours, TA duties, reviews, research, PD, payroll, leave, benefits |
| 006_community.sql | 4 | guardians, conversations, meetings, forum, announcements, events |
| 007_change_requests.sql | 5 | CR-01…CR-09 as **data only** |

4. Run `flask --app run migrate` to upgrade an existing database, or `flask --app run init-db` to create one with demo data. `test_migrations_are_idempotent` checks that running the migrator again applies nothing.

---

## 8. Performance, security and operations

- **Indexes:** on booking time ranges, messages per conversation, notifications per user, audit entity, and on every EAV `(attribute_id, value)` (search) and `entity_id` (load). Unique indexes back every natural key.
- **EAV performance:** list pages load the list-visible attributes with one query per attribute for the whole page (`eav.bulk_display`), not one query per row. `v_eav_value` supports reporting.
- **Security:** passwords are salted hashes (Werkzeug). All SQL is parameterised. Foreign keys are enforced on every connection. Authorisation is checked server-side on every route, and the most sensitive rules are also enforced in the DB (BR-61, BR-62).
- **Portability:** the schema uses standard SQL plus SQLite triggers. Moving to PostgreSQL means translating the trigger bodies to `plpgsql`; generated columns, partial indexes and CHECKs map one-to-one.
- **Backup:** the SQLite file (`instance/ums.sqlite3`) can be copied online using `.backup`.
