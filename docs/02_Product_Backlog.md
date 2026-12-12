# Product Backlog - University Management System (UMS)

> Generated from `scrum/backlog.py` by `python scrum/generate.py` - edit the data file, not this document.

**14 epics · 69 user stories · 263 story points · 6 sprints** (+ 10 anticipated future items in the icebox).

Priorities use MoSCoW (Must / Should / Could) and map to Jira priorities High / Medium / Low. Estimates are story points (Fibonacci) from Planning Poker.

## Definition of Ready

- Story written as 'As a ... I want ... so that ...' and linked to an epic
- Acceptance criteria (testable, Given/When/Then where rule-heavy) agreed with the PO
- Business rules identified and numbered (BR-xx) when they must be enforced by the database
- Anticipated change + design response recorded (change anticipation)
- Estimated in story points by the whole team (Planning Poker) and <= 8 points
- Dependencies known; UI sketch for new screens

## Definition of Done

- Code merged to main through a reviewed pull request referencing the Jira key
- All acceptance criteria demonstrated in the Sprint Review
- Business rules enforced in the database (constraint/trigger) and covered by automated tests
- CI green (whole test-suite passes)
- Migration added for schema changes (never editing an applied migration)
- Role-based access checked (403 for unauthorised roles)
- Documentation/backlog updated, Jira issue moved to Done

## Overview by epic

| Epic | Module | Title | Stories | Points | Sprint(s) |
|---|---|---|---|---|---|
| E0 | Platform | Platform foundation & EAV engine | 10 | 40 | 0 |
| E1 | Facilities | Classroom and laboratory management | 5 | 24 | 1 |
| E2 | Facilities | Administrative office automation | 5 | 23 | 1 |
| E3 | Facilities | Resource allocation | 3 | 11 | 1 |
| E4 | Curriculum | Core and elective subject management | 5 | 19 | 2 |
| E5 | Curriculum | Technology integration (LMS) | 3 | 11 | 2 |
| E6 | Curriculum | Assessment and evaluation | 6 | 27 | 2 |
| E7 | Staff | Professor and TA management | 4 | 15 | 3 |
| E8 | Staff | Performance tracking | 3 | 11 | 3 |
| E9 | Staff | Payroll and HR integration | 4 | 16 | 3 |
| E10 | Community | Parent-to-teacher communication | 3 | 13 | 4 |
| E11 | Community | Student-to-staff communication | 3 | 13 | 4 |
| E12 | Community | Announcements and events | 3 | 12 | 4 |
| E13 | Platform | Change requests, API and release hardening | 12 | 28 | 5 |

## Overview of all stories

| ID | Story | Epic | Sprint | Pts | Priority | Status |
|---|---|---|---|---|---|---|
| US-01 | Project repository, branching strategy and CI | E0 | 0 | 3 | Must | Done |
| US-02 | Secure login and role-based access | E0 | 0 | 5 | Must | Done |
| US-03 | Users with multiple roles | E0 | 0 | 3 | Must | Done |
| US-04 | Versioned database migrations | E0 | 0 | 3 | Must | Done |
| US-05 | EAV engine with typed values | E0 | 0 | 8 | Must | Done |
| US-06 | EAV attribute designer | E0 | 0 | 5 | Must | Done |
| US-07 | Custom entity types (pure EAV) with generic screens | E0 | 0 | 5 | Should | Done |
| US-08 | Admin-managed lookup lists | E0 | 0 | 2 | Should | Done |
| US-09 | Audit log and in-app notifications | E0 | 0 | 3 | Should | Done |
| US-10 | Role-based dashboard | E0 | 0 | 3 | Should | Done |
| US-11 | Room and lab catalogue | E1 | 1 | 3 | Must | Done |
| US-12 | Room availability search | E1 | 1 | 5 | Must | Done |
| US-13 | Reserve rooms for classes and events | E1 | 1 | 8 | Must | Done |
| US-14 | Booking approval workflow and usage tracking | E1 | 1 | 3 | Should | Done |
| US-15 | Report and track maintenance issues | E1 | 1 | 5 | Must | Done |
| US-16 | Student records management | E2 | 1 | 5 | Must | Done |
| US-17 | Online admission application | E2 | 1 | 5 | Must | Done |
| US-18 | Admission review and decision | E2 | 1 | 5 | Must | Done |
| US-19 | Generate transcripts | E2 | 1 | 5 | Must | Done |
| US-20 | Transcript request workflow | E2 | 1 | 3 | Should | Done |
| US-21 | Resource inventory | E3 | 1 | 3 | Must | Done |
| US-22 | Allocate resources | E3 | 1 | 5 | Must | Done |
| US-23 | Track allocations and returns | E3 | 1 | 3 | Should | Done |
| US-24 | Course catalogue | E4 | 2 | 3 | Must | Done |
| US-25 | Program structure: core and elective | E4 | 2 | 5 | Must | Done |
| US-26 | Prerequisites | E4 | 2 | 3 | Must | Done |
| US-27 | Schedule course sections | E4 | 2 | 3 | Must | Done |
| US-28 | View core subjects and select electives | E4 | 2 | 5 | Must | Done |
| US-29 | LMS integration per section | E5 | 2 | 5 | Must | Done |
| US-30 | Multimedia learning content | E5 | 2 | 3 | Must | Done |
| US-31 | LMS export feed (API) | E5 | 2 | 3 | Should | Done |
| US-32 | Create assessments | E6 | 2 | 5 | Must | Done |
| US-33 | Online auto-graded quizzes | E6 | 2 | 8 | Must | Done |
| US-34 | Submit assignments online | E6 | 2 | 3 | Must | Done |
| US-35 | Grade with feedback | E6 | 2 | 3 | Must | Done |
| US-36 | Secure grade release and viewing | E6 | 2 | 5 | Must | Done |
| US-37 | Final grade computation | E6 | 2 | 3 | Should | Done |
| US-38 | Academic staff directory | E7 | 3 | 5 | Must | Done |
| US-39 | Staff records | E7 | 3 | 3 | Must | Done |
| US-40 | Manage office hours | E7 | 3 | 2 | Must | Done |
| US-41 | TA duty board | E7 | 3 | 5 | Should | Done |
| US-42 | Performance reviews | E8 | 3 | 5 | Must | Done |
| US-43 | Publish faculty research | E8 | 3 | 3 | Must | Done |
| US-44 | Professional development | E8 | 3 | 3 | Should | Done |
| US-45 | Payroll self-service | E9 | 3 | 3 | Must | Done |
| US-46 | Import payroll from the HR system | E9 | 3 | 5 | Must | Done |
| US-47 | Leave requests | E9 | 3 | 5 | Must | Done |
| US-48 | Benefits | E9 | 3 | 3 | Should | Done |
| US-49 | Link and verify parents | E10 | 4 | 3 | Must | Done |
| US-50 | Parent portal: child progress | E10 | 4 | 5 | Must | Done |
| US-51 | Secure parent-teacher messaging | E10 | 4 | 5 | Must | Done |
| US-52 | Student-staff messaging | E11 | 4 | 3 | Must | Done |
| US-53 | Request meetings with professors | E11 | 4 | 5 | Must | Done |
| US-54 | Q&A and academic guidance forum | E11 | 4 | 5 | Should | Done |
| US-55 | Targeted announcements | E12 | 4 | 5 | Must | Done |
| US-56 | Events and deadlines calendar | E12 | 4 | 5 | Must | Done |
| US-57 | Urgent notifications | E12 | 4 | 2 | Should | Done |
| US-58 | CR-01 Room features (CR-01) | E13 | 5 | 2 | Should | Done |
| US-59 | CR-02 Licence data (CR-02) | E13 | 5 | 2 | Should | Done |
| US-60 | CR-03 Medicine admission data (CR-03) | E13 | 5 | 2 | Should | Done |
| US-61 | CR-04 Course language & accreditation (CR-04) | E13 | 5 | 2 | Should | Done |
| US-62 | CR-05 ORCID & LinkedIn (CR-05) | E13 | 5 | 1 | Could | Done |
| US-63 | CR-06 Student emergency contact & scholarship (CR-06) | E13 | 5 | 1 | Could | Done |
| US-64 | CR-07 Online event link (CR-07) | E13 | 5 | 1 | Could | Done |
| US-65 | CR-08 Student clubs & lab safety inspections (CR-08) | E13 | 5 | 3 | Should | Done |
| US-66 | CR-09 New room and resource types (CR-09) | E13 | 5 | 1 | Could | Done |
| US-67 | REST API for integrations | E13 | 5 | 5 | Should | Done |
| US-68 | Automated test suite | E13 | 5 | 5 | Must | Done |
| US-69 | Documentation and release v1.0 | E13 | 5 | 3 | Must | In progress |

## Platform (cross-cutting)

### E0 - Platform foundation & EAV engine

_Authentication, multi-role authorisation, versioned migrations, audit/notifications and the Entity-Attribute-Value engine used by every module._

#### US-01 · Project repository, branching strategy and CI

**Sprint** 0 · **Points** 3 · **Priority** Must

> As a **development team**, I want **a shared Git repository with a branching strategy and automated tests on every push**, so that **we integrate continuously and never break main**.

**Acceptance criteria**

- [x] Given a push or pull request, when CI runs, then the whole test-suite runs and the result is visible on the PR
- [x] main is protected: changes arrive through reviewed pull requests from feature branches named feature/SCRUM-<id>-<slug>
- [x] README explains how to run the system locally in under 5 minutes

**Change anticipation**

- *Anticipated change:* CI provider or Python version may change
- *Design response:* CI defined as code (.github/workflows/ci.yml) with a version matrix

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `.github/workflows/ci.yml, README.md`

#### US-02 · Secure login and role-based access

**Sprint** 0 · **Points** 5 · **Priority** Must

> As a **university user**, I want **to log in with my account and only see the functions of my role(s)**, so that **data is protected and the interface is not cluttered**.

**Acceptance criteria**

- [x] Given valid credentials, when I log in, then I land on my role-specific dashboard
- [x] Given invalid credentials, then an error is shown and no session is created
- [x] Given a user without the required role, when they open a protected URL, then HTTP 403 is returned
- [x] Passwords are stored as salted hashes only

**Change anticipation**

- *Anticipated change:* SSO / LDAP login and new roles (e.g. alumni, auditor) will be requested
- *Design response:* Roles are rows in `role`; access checks use role codes; authentication isolated in app/auth.py so an SSO provider can replace it

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `app/auth.py, role, user_role`

#### US-03 · Users with multiple roles

**Sprint** 0 · **Points** 3 · **Priority** Must

> As a **administrator**, I want **to create users and give them one or more roles**, so that **a professor who is also a parent uses a single account**.

**Acceptance criteria**

- [x] Given a user, when I tick several roles, then the user gets the union of their permissions
- [x] I can deactivate a user and reset a password; a deactivated user cannot log in

**Change anticipation**

- *Anticipated change:* People change roles every semester (TA becomes lecturer)
- *Design response:* M:N user_role table, no role column on the user

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/admin/users`

#### US-04 · Versioned database migrations

**Sprint** 0 · **Points** 3 · **Priority** Must

> As a **development team**, I want **schema changes to be applied automatically and exactly once per environment**, so that **every sprint can evolve the database without data loss**.

**Acceptance criteria**

- [x] Numbered SQL files in database/migrations are applied in order and recorded in schema_migration
- [x] Running the migrator twice applies nothing the second time
- [x] Admin > Schema shows applied migrations, tables and business-rule triggers

**Change anticipation**

- *Anticipated change:* Each sprint adds tables; production data must survive
- *Design response:* Append-only migrations, never edit an applied one

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `app/db.py::migrate, /admin/schema`

#### US-05 · EAV engine with typed values

**Sprint** 0 · **Points** 8 · **Priority** Must

> As a **administrator**, I want **to attach new attributes to rooms, courses, staff, students, ... without changing the database**, so that **new data requirements are delivered in minutes instead of a release**.

**Acceptance criteria**

- [x] Attributes have a type (text, textarea, number, decimal, boolean, select, date, datetime, e-mail, url)
- [x] Values are stored in typed value tables; the DB rejects a value in the wrong table (EAV-02), invalid booleans (EAV-03), foreign options (EAV-04), out-of-range numbers (EAV-05) and duplicates of unique attributes (EAV-06)
- [x] Every value change is kept in eav_value_history
- [x] Entities can be searched by attribute value (=, <>, <, >, contains)

**Change anticipation**

- *Anticipated change:* Unknown future attributes in every module
- *Design response:* Hybrid EAV: stable columns relational, volatile attributes in EAV

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `app/eav.py, 002_eav.sql`

#### US-06 · EAV attribute designer

**Sprint** 0 · **Points** 5 · **Priority** Must

> As a **administrator**, I want **a screen to create, edit, deactivate attributes, their validation rules and select options**, so that **I do not need a developer to add a field**.

**Acceptance criteria**

- [x] Given an entity type, when I add an attribute, then it immediately appears on that entity's forms, detail pages and (optionally) list columns
- [x] I can set required, unique, searchable, show-in-list, min/max, regex, help text and options
- [x] An attribute with stored values cannot be deleted (only deactivated) and its storage type cannot change (EAV-08)

**Change anticipation**

- *Anticipated change:* Admins will need grouping/ordering of many attributes
- *Design response:* eav_attribute_group + sort_order already in the schema

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/admin/eav/<type>`

#### US-07 · Custom entity types (pure EAV) with generic screens

**Sprint** 0 · **Points** 5 · **Priority** Should

> As a **administrator**, I want **to define a completely new kind of record (e.g. Student Club) and manage its records**, so that **new business objects need no new table, code or deployment**.

**Acceptance criteria**

- [x] Given a new entity type and its attributes, then list/search/create/edit/delete screens work automatically
- [x] Values of a deleted record are removed (cascade trigger)
- [x] Values must belong to an existing record of that type (EAV-07)

**Change anticipation**

- *Anticipated change:* Departments will invent new registers (clubs, inspections, scholarships)
- *Design response:* storage='eav' entity types + eav_entity table

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/admin/records/<type>`

#### US-08 · Admin-managed lookup lists

**Sprint** 0 · **Points** 2 · **Priority** Should

> As a **administrator**, I want **to add values to code lists such as room types, resource types, staff types and event categories**, so that **new categories do not require a developer**.

**Acceptance criteria**

- [x] New lookup values are available in all drop-downs immediately
- [x] Values can be disabled without deleting historical references

**Change anticipation**

- *Anticipated change:* New room/resource/event categories
- *Design response:* Generic `lookup` table referenced by FK

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/admin/lookups`

#### US-09 · Audit log and in-app notifications

**Sprint** 0 · **Points** 3 · **Priority** Should

> As a **user**, I want **to be notified about events that concern me and administrators want an audit trail**, so that **nothing important is missed and actions are traceable**.

**Acceptance criteria**

- [x] Important actions (approve, allocate, grade, ...) write to audit_log
- [x] Notifications show an unread counter and mark as read when opened

**Change anticipation**

- *Anticipated change:* E-mail/SMS/push channels will be requested
- *Design response:* Notifications stored once; delivery channels can be added as consumers

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `audit_log, notification, /notifications`

#### US-10 · Role-based dashboard

**Sprint** 0 · **Points** 3 · **Priority** Should

> As a **user**, I want **a dashboard with my courses, due work, children, announcements, events and notifications**, so that **I see what matters to me on one page**.

**Acceptance criteria**

- [x] Students see enrolled courses and work due
- [x] Staff see their teaching
- [x] Parents see their children
- [x] Managers see KPIs

**Change anticipation**

- *Anticipated change:* New widgets per role
- *Design response:* Dashboard assembles independent widgets

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/ (app/modules/main.py)`

### E13 - Change requests, API and release hardening

_Change requests raised in Sprint Reviews, REST API for integrations, automated tests and release._

#### US-58 · CR-01 Room features

**Sprint** 5 · **Points** 2 · **Priority** Should · **Origin** CR-01

> As a **facilities manager**, I want **to record smart boards, wheelchair access and number of computers per room**, so that **lecturers can choose suitable rooms**.

**Acceptance criteria**

- [x] Three new room attributes visible on forms, lists and filters
- [x] No DDL in the migration

**Change anticipation**

- *Anticipated change:* More features later
- *Design response:* EAV attributes (data-only migration 007)

**Tasks:** Data-only migration for CR-01 (no DDL); Verify attributes on forms, lists and filters; Automated test

**Implemented in:** `007_change_requests.sql`

#### US-59 · CR-02 Licence data

**Sprint** 5 · **Points** 2 · **Priority** Should · **Origin** CR-02

> As a **IT administrator**, I want **to store licence key (unique), expiry and asset tag on resources**, so that **licences are audited**.

**Acceptance criteria**

- [x] license_key and asset_tag unique (EAV-06)
- [x] Expiry shown in resource list

**Change anticipation**

- *Anticipated change:* Other asset data
- *Design response:* EAV attributes

**Tasks:** Data-only migration for CR-02 (no DDL); Verify attributes on forms, lists and filters; Automated test

**Implemented in:** `007_change_requests.sql`

#### US-60 · CR-03 Medicine admission data

**Sprint** 5 · **Points** 2 · **Priority** Should · **Origin** CR-03

> As a **admissions officer**, I want **entrance-exam score (0-100) and interview date on applications**, so that **Medicine can select candidates**.

**Acceptance criteria**

- [x] Fields on the public form and review page
- [x] Score range enforced by DB (EAV-05)

**Change anticipation**

- *Anticipated change:* Other faculties' fields
- *Design response:* EAV attributes

**Tasks:** Data-only migration for CR-03 (no DDL); Verify attributes on forms, lists and filters; Automated test

**Implemented in:** `007_change_requests.sql`

#### US-61 · CR-04 Course language & accreditation

**Sprint** 5 · **Points** 2 · **Priority** Should · **Origin** CR-04

> As a **accreditation officer**, I want **teaching language (select) and accreditation code per course**, so that **accreditation reports are possible**.

**Acceptance criteria**

- [x] Language options English/Arabic/French
- [x] Shown in catalogue

**Change anticipation**

- *Anticipated change:* More languages
- *Design response:* EAV select attribute with options

**Tasks:** Data-only migration for CR-04 (no DDL); Verify attributes on forms, lists and filters; Automated test

**Implemented in:** `007_change_requests.sql`

#### US-62 · CR-05 ORCID & LinkedIn

**Sprint** 5 · **Points** 1 · **Priority** Could · **Origin** CR-05

> As a **HR officer**, I want **ORCID iD (validated, unique) and LinkedIn on staff**, so that **research profiles are linked**.

**Acceptance criteria**

- [x] ORCID regex validated

**Change anticipation**

- *Anticipated change:* Other identifiers
- *Design response:* EAV with validation_regex

**Tasks:** Data-only migration for CR-05 (no DDL); Verify attributes on forms, lists and filters; Automated test

**Implemented in:** `007_change_requests.sql`

#### US-63 · CR-06 Student emergency contact & scholarship

**Sprint** 5 · **Points** 1 · **Priority** Could · **Origin** CR-06

> As a **registrar**, I want **emergency contact and scholarship flag on students**, so that **student welfare data is available**.

**Acceptance criteria**

- [x] Fields on student form; scholarship visible in list

**Change anticipation**

- *Anticipated change:* More welfare data
- *Design response:* EAV attributes

**Tasks:** Data-only migration for CR-06 (no DDL); Verify attributes on forms, lists and filters; Automated test

**Implemented in:** `007_change_requests.sql`

#### US-64 · CR-07 Online event link

**Sprint** 5 · **Points** 1 · **Priority** Could · **Origin** CR-07

> As a **event organiser**, I want **an online meeting link on events**, so that **hybrid events are possible**.

**Acceptance criteria**

- [x] URL validated; shown as link on calendar

**Change anticipation**

- *Anticipated change:* Streaming platforms
- *Design response:* EAV url attribute

**Tasks:** Data-only migration for CR-07 (no DDL); Verify attributes on forms, lists and filters; Automated test

**Implemented in:** `007_change_requests.sql`

#### US-65 · CR-08 Student clubs & lab safety inspections

**Sprint** 5 · **Points** 3 · **Priority** Should · **Origin** CR-08

> As a **student affairs / lab safety officer**, I want **registers for student clubs and lab safety inspections**, so that **these processes are digitised too**.

**Acceptance criteria**

- [x] Two new entity types with attributes, generic screens and search
- [x] Zero tables created

**Change anticipation**

- *Anticipated change:* More registers
- *Design response:* Pure EAV entity types

**Tasks:** Data-only migration for CR-08 (no DDL); Verify attributes on forms, lists and filters; Automated test

**Implemented in:** `/admin/records/student_club`

#### US-66 · CR-09 New room and resource types

**Sprint** 5 · **Points** 1 · **Priority** Could · **Origin** CR-09

> As a **facilities manager**, I want **'Recording Studio' room type and 'Vehicle' resource type**, so that **new facilities can be managed**.

**Acceptance criteria**

- [x] Values selectable in forms

**Change anticipation**

- *Anticipated change:* More categories
- *Design response:* Lookup rows

**Tasks:** Data-only migration for CR-09 (no DDL); Verify attributes on forms, lists and filters; Automated test

**Implemented in:** `007_change_requests.sql`

#### US-67 · REST API for integrations

**Sprint** 5 · **Points** 5 · **Priority** Should

> As a **integration developer**, I want **JSON endpoints for EAV, rooms, courses, grades, announcements and events**, so that **mobile apps and external systems can integrate**.

**Acceptance criteria**

- [x] Authenticated JSON endpoints
- [x] EAV values can be read/updated with validation (400 on invalid)

**Change anticipation**

- *Anticipated change:* Mobile app
- *Design response:* Stable /api contract

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `app/modules/api.py`

#### US-68 · Automated test suite

**Sprint** 5 · **Points** 5 · **Priority** Must

> As a **development team**, I want **automated tests for every business rule, the EAV model and every user story**, so that **regressions are caught by CI**.

**Acceptance criteria**

- [x] Rule tests per BR/EAV rule
- [x] Workflow test per epic
- [x] Every page renders for every role

**Change anticipation**

- *Anticipated change:* New rules
- *Design response:* One test per rule convention

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `tests/`

#### US-69 · Documentation and release v1.0

**Sprint** 5 · **Points** 3 · **Priority** Must

> As a **stakeholder**, I want **user, architecture and process documentation**, so that **the system can be operated and evolved**.

**Acceptance criteria**

- [x] README quick start
- [x] Backlog, sprint plans, change anticipation, DB architecture, EAV, Jira and teamwork docs

**Change anticipation**

- *Anticipated change:* Docs drift
- *Design response:* Backlog docs generated from scrum/backlog.py

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `docs/`


## Facilities module

### E1 - Classroom and laboratory management

_Scheduling, booking and tracking usage of classrooms and labs: availability, reservations for classes/events, maintenance reporting._

#### US-11 · Room and lab catalogue

**Sprint** 1 · **Points** 3 · **Priority** Must

> As a **facilities manager**, I want **to maintain rooms and labs with building, type, capacity, department and custom features**, so that **everyone has accurate information about teaching spaces**.

**Acceptance criteria**

- [x] I can create/edit rooms; code is unique; capacity > 0 (BR-10)
- [x] Inactive rooms cannot be booked (BR-14)
- [x] Custom attributes (EAV) appear on the room form and list

**Change anticipation**

- *Anticipated change:* New room features will be requested (smart boards, accessibility...)
- *Design response:* Room is a hybrid EAV entity; types in lookup

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/rooms`

#### US-12 · Room availability search

**Sprint** 1 · **Points** 5 · **Priority** Must

> As a **lecturer or student**, I want **to search rooms free in a time window with a minimum capacity and features**, so that **I can quickly find a suitable room**.

**Acceptance criteria**

- [x] Given a time window, then only rooms without overlapping pending/approved bookings are listed
- [x] I can filter by type, minimum capacity and any EAV attribute (e.g. smart board = yes)
- [x] An API endpoint returns the same result as JSON

**Change anticipation**

- *Anticipated change:* Filters on new features
- *Design response:* EAV attribute filter is generic

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/rooms?free_from=..., /api/rooms/available`

#### US-13 · Reserve rooms for classes and events

**Sprint** 1 · **Points** 8 · **Priority** Must

> As a **lecturer or staff member**, I want **to book a room once or weekly for a class, exam, meeting or event**, so that **spaces are reserved without double-booking**.

**Acceptance criteria**

- [x] Given an overlapping active booking, when I book, then the request is rejected (BR-12) with a clear message
- [x] Attendees above capacity are rejected (BR-13); end must be after start (BR-11)
- [x] Weekly recurrence creates linked occurrences (recurrence_group)
- [x] Class bookings by teaching staff are auto-approved

**Change anticipation**

- *Anticipated change:* Recurrence rules (bi-weekly, term-long) and new purposes
- *Design response:* Purposes in lookup; recurrence_group column

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/bookings/new`

#### US-14 · Booking approval workflow and usage tracking

**Sprint** 1 · **Points** 3 · **Priority** Should

> As a **facilities manager**, I want **to approve or reject pending bookings and requesters to cancel their own**, so that **space usage is controlled**.

**Acceptance criteria**

- [x] Pending bookings can be approved/rejected by Facilities
- [x] The requester is notified of the decision
- [x] Cancelled bookings free the slot
- [x] Facilities sees a usage report per room for a date range: bookings, hours booked, utilisation and occupancy

**Change anticipation**

- *Anticipated change:* Approval rules per room type
- *Design response:* Status with CHECK; approval logic in one function

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/bookings, /facilities/usage`

#### US-15 · Report and track maintenance issues

**Sprint** 1 · **Points** 5 · **Priority** Must

> As a **room user**, I want **to report a problem in a room and follow its resolution**, so that **rooms are kept in working order**.

**Acceptance criteria**

- [x] Anyone can report an issue with priority
- [x] Facilities is notified, assigns a technician and updates status
- [x] resolved_at is set exactly when status is resolved/closed (BR-15)
- [x] Room page shows maintenance history

**Change anticipation**

- *Anticipated change:* SLA by priority, external contractors
- *Design response:* assigned_to references users; priority CHECK list

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/maintenance`

### E2 - Administrative office automation

_Digitise paper processes: student records, transcript generation, admission applications._

#### US-16 · Student records management

**Sprint** 1 · **Points** 5 · **Priority** Must

> As a **registrar**, I want **to create, search and update student records**, so that **paper files are no longer needed**.

**Acceptance criteria**

- [x] Creating a student creates a login and a unique student number
- [x] I can search by name, number or e-mail
- [x] Status (active, suspended, graduated, withdrawn) is controlled
- [x] Custom attributes (EAV) are supported

**Change anticipation**

- *Anticipated change:* Ministry requires new student fields every year
- *Design response:* Student is a hybrid EAV entity

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/students`

#### US-17 · Online admission application

**Sprint** 1 · **Points** 5 · **Priority** Must

> As a **applicant**, I want **to apply online without an account**, so that **I do not need to submit paper forms**.

**Acceptance criteria**

- [x] A public form collects personal data, program, previous GPA (0-4) and statement
- [x] Only one open application per e-mail and program (BR-17)
- [x] Program-specific extra fields come from EAV

**Change anticipation**

- *Anticipated change:* Each faculty wants different application fields
- *Design response:* Admission application is a hybrid EAV entity

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/admissions/apply`

#### US-18 · Admission review and decision

**Sprint** 1 · **Points** 5 · **Priority** Must

> As a **registrar**, I want **to review applications and record decisions**, so that **admitted applicants become students automatically**.

**Acceptance criteria**

- [x] Applications can be filtered by status
- [x] Accepting creates the student record and login (BR-16)
- [x] Decision and reviewer are recorded

**Change anticipation**

- *Anticipated change:* Multi-step committee approval
- *Design response:* Status workflow in CHECK; decision logic isolated

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/admissions/<id>`

#### US-19 · Generate transcripts

**Sprint** 1 · **Points** 5 · **Priority** Must

> As a **student or registrar**, I want **to generate a transcript with grades, credits and GPA**, so that **transcripts are produced instantly**.

**Acceptance criteria**

- [x] Transcript lists terms, courses, credits, letter grades and grade points
- [x] GPA uses the data-driven grade_scale
- [x] Printable (save as PDF)
- [x] Only the student, verified guardians, their teachers and the registrar can open it

**Change anticipation**

- *Anticipated change:* Grading scale changes
- *Design response:* grade_scale table instead of hard-coded scale

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/students/<id>/transcript`

#### US-20 · Transcript request workflow

**Sprint** 1 · **Points** 3 · **Priority** Should

> As a **student**, I want **to request an official transcript and be notified when it is issued**, so that **I can track my request**.

**Acceptance criteria**

- [x] Students submit requests with a purpose
- [x] Registrar issues or rejects; issued_at set iff issued
- [x] Student is notified

**Change anticipation**

- *Anticipated change:* Payment for official transcripts
- *Design response:* Request table can later reference a payment

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/transcript-requests`

### E3 - Resource allocation

_Allocate and track equipment, software licences and other resources to departments, faculty or students._

#### US-21 · Resource inventory

**Sprint** 1 · **Points** 3 · **Priority** Must

> As a **facilities manager**, I want **to register equipment, licences and other resources with quantities and owner department**, so that **we know what the university owns**.

**Acceptance criteria**

- [x] Resources have unique code, type (lookup), total quantity >= 0
- [x] Available = total - active allocations is displayed
- [x] Custom attributes (EAV) per resource

**Change anticipation**

- *Anticipated change:* New resource types and attributes (licence key, expiry)
- *Design response:* Types in lookup, attributes in EAV

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/resources`

#### US-22 · Allocate resources

**Sprint** 1 · **Points** 5 · **Priority** Must

> As a **facilities manager**, I want **to allocate units of a resource to a department, a staff member or a student**, so that **resources are distributed fairly and traceably**.

**Acceptance criteria**

- [x] Exactly one target consistent with the target type (BR-18)
- [x] Allocation beyond available stock is rejected (BR-19)
- [x] Stock cannot drop below what is allocated (BR-20)
- [x] Holder is notified

**Change anticipation**

- *Anticipated change:* New target types (projects, clubs)
- *Design response:* target_type CHECK + nullable FKs; extendable

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/resources/<id>`

#### US-23 · Track allocations and returns

**Sprint** 1 · **Points** 3 · **Priority** Should

> As a **facilities manager**, I want **to see who holds what and mark returns**, so that **nothing gets lost**.

**Acceptance criteria**

- [x] Allocation history with due-back date
- [x] Mark returned frees stock
- [x] Users see resources allocated to them

**Change anticipation**

- *Anticipated change:* Reminders for overdue items
- *Design response:* due_back stored; reminders can be a scheduled job

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/facilities/resources`


## Curriculum module

### E4 - Core and elective subject management

_Define, organise and manage the course catalogue; students view core subjects and select electives._

#### US-24 · Course catalogue

**Sprint** 2 · **Points** 3 · **Priority** Must

> As a **registrar**, I want **to define and maintain courses (code, title, credits, department, description)**, so that **the catalogue is always current**.

**Acceptance criteria**

- [x] Course code unique, credits 1-12 (BR-31)
- [x] Catalogue searchable and filterable by program and department
- [x] Custom attributes via EAV

**Change anticipation**

- *Anticipated change:* Accreditation data per course
- *Design response:* Course is a hybrid EAV entity

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/curriculum/catalog`

#### US-25 · Program structure: core and elective

**Sprint** 2 · **Points** 5 · **Priority** Must

> As a **registrar**, I want **to mark a course as core or elective per program with a recommended year**, so that **each program has a clear structure**.

**Acceptance criteria**

- [x] Same course can be core in one program and elective in another
- [x] Catalogue filtered by program shows core/elective

**Change anticipation**

- *Anticipated change:* Programs restructure frequently
- *Design response:* core/elective is an attribute of program_course, not of course

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/curriculum/courses/<id>/edit`

#### US-26 · Prerequisites

**Sprint** 2 · **Points** 3 · **Priority** Must

> As a **registrar**, I want **to define prerequisites**, so that **students only take courses they are prepared for**.

**Acceptance criteria**

- [x] A course cannot be its own prerequisite (BR-32)
- [x] Enrolment is rejected if prerequisites are not passed (BR-36)

**Change anticipation**

- *Anticipated change:* Co-requisites / minimum grade
- *Design response:* Separate course_prerequisite table can gain a min_grade column

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `course_prerequisite`

#### US-27 · Schedule course sections

**Sprint** 2 · **Points** 3 · **Priority** Must

> As a **registrar**, I want **to open sections per term with instructor, TAs, room, schedule, capacity and delivery mode**, so that **students can enrol**.

**Acceptance criteria**

- [x] Section code unique per course and term
- [x] Delivery mode in_person/online/hybrid
- [x] Only one current term (BR-30)

**Change anticipation**

- *Anticipated change:* Hybrid/online delivery
- *Design response:* delivery_mode column + LMS integration

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/curriculum/sections/new`

#### US-28 · View core subjects and select electives

**Sprint** 2 · **Points** 5 · **Priority** Must

> As a **student**, I want **to see my program's core subjects and choose electives offered this term**, so that **I can plan my studies**.

**Acceptance criteria**

- [x] My program page lists core and electives with my status and prerequisites
- [x] I can enrol/drop with one click
- [x] Full sections (BR-34), inactive students (BR-35) and duplicates (BR-33) are rejected

**Change anticipation**

- *Anticipated change:* Waiting lists
- *Design response:* Enrollment status CHECK can gain 'waitlisted'

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/curriculum/my-program`

### E5 - Technology integration (LMS)

_Integration with learning management systems for assignments, quizzes and multimedia content delivery._

#### US-29 · LMS integration per section

**Sprint** 2 · **Points** 5 · **Priority** Must

> As a **lecturer**, I want **to connect my section to Moodle/Canvas/Blackboard/Google Classroom and sync**, so that **online assignments and quizzes live where students expect them**.

**Acceptance criteria**

- [x] Provider, external course id and URL stored per section
- [x] Sync now updates last_synced_at
- [x] Students see a link to the LMS course

**Change anticipation**

- *Anticipated change:* Additional LMS providers / LTI 1.3
- *Design response:* Provider CHECK list + JSON export feed decouple the connector

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/curriculum/sections/<id>`

#### US-30 · Multimedia learning content

**Sprint** 2 · **Points** 3 · **Priority** Must

> As a **lecturer**, I want **to publish documents, videos, audio, links and notes per week**, so that **students find all material in one place**.

**Acceptance criteria**

- [x] Content has type and week; URL or text required (BR-37)
- [x] Only enrolled students and teachers can see content
- [x] Students are notified

**Change anticipation**

- *Anticipated change:* New content types (H5P, SCORM)
- *Design response:* content_type list extendable

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `learning_content`

#### US-31 · LMS export feed (API)

**Sprint** 2 · **Points** 3 · **Priority** Should

> As a **LMS connector**, I want **a JSON feed with content, assessments and roster**, so that **the external LMS stays in sync**.

**Acceptance criteria**

- [x] GET /api/lms/sections/<id>/export returns section, lms, content, assessments, roster
- [x] Only teachers/registrar can read it

**Change anticipation**

- *Anticipated change:* Different LMS payload formats
- *Design response:* Stable JSON contract, adapters outside the core

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/api/lms/sections/<id>/export`

### E6 - Assessment and evaluation

_Professors create, administer and grade assignments and exams; students securely view grades and feedback._

#### US-32 · Create assessments

**Sprint** 2 · **Points** 5 · **Priority** Must

> As a **lecturer**, I want **to create assignments, quizzes, midterms, finals and projects with max score, weight and due date**, so that **the course assessment plan is explicit**.

**Acceptance criteria**

- [x] Total weight per section can never exceed 100% (BR-38)
- [x] Assessments can be draft or published
- [x] Custom attributes via EAV

**Change anticipation**

- *Anticipated change:* Rubrics, late penalties
- *Design response:* assessment is a hybrid EAV entity

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/curriculum/sections/<id>/assessments/new`

#### US-33 · Online auto-graded quizzes

**Sprint** 2 · **Points** 8 · **Priority** Must

> As a **lecturer**, I want **to build multiple-choice quizzes that are graded automatically**, so that **grading effort is reduced**.

**Acceptance criteria**

- [x] Questions have points and options with one correct answer
- [x] Students submit once (BR-39); score is scaled to max score
- [x] Answers are stored for review

**Change anticipation**

- *Anticipated change:* Other question types (true/false, short answer)
- *Design response:* quiz_question/quiz_option tables are type-agnostic

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/curriculum/assessments/<id>`

#### US-34 · Submit assignments online

**Sprint** 2 · **Points** 3 · **Priority** Must

> As a **student**, I want **to submit my work online**, so that **I do not need to hand in paper**.

**Acceptance criteria**

- [x] Only enrolled students can submit (BR-41)
- [x] One submission per assessment

**Change anticipation**

- *Anticipated change:* File uploads
- *Design response:* content column can hold a link; file storage can be added

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/curriculum/assessments/<id>`

#### US-35 · Grade with feedback

**Sprint** 2 · **Points** 3 · **Priority** Must

> As a **lecturer or TA**, I want **to enter scores and written feedback**, so that **students know how to improve**.

**Acceptance criteria**

- [x] Score cannot exceed max score (BR-40)
- [x] Grader and time recorded
- [x] TAs of the section can grade

**Change anticipation**

- *Anticipated change:* Second marking
- *Design response:* graded_by recorded; table can gain moderation fields

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/curriculum/assessments/<id>/grade`

#### US-36 · Secure grade release and viewing

**Sprint** 2 · **Points** 5 · **Priority** Must

> As a **student**, I want **to see my grades and feedback once released**, so that **I get feedback securely**.

**Acceptance criteria**

- [x] Grades hidden until the lecturer releases them
- [x] A student only sees their own grades (403 otherwise)
- [x] Verified guardians can see their child's grades

**Change anticipation**

- *Anticipated change:* Privacy regulations
- *Design response:* Access centralised in services.can_view_student

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/curriculum/grades`

#### US-37 · Final grade computation

**Sprint** 2 · **Points** 3 · **Priority** Should

> As a **lecturer**, I want **to compute final percentages and letter grades**, so that **results are consistent**.

**Acceptance criteria**

- [x] Only possible when weights total 100%
- [x] Letter from grade_scale; enrolment becomes completed
- [x] Students notified

**Change anticipation**

- *Anticipated change:* Grade scale changes
- *Design response:* grade_scale table

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/curriculum/sections/<id>/finalize`


## Staff module

### E7 - Professor and TA management

_Central directory of academic staff with contact info, office hours and assigned courses; TA role and responsibility management._

#### US-38 · Academic staff directory

**Sprint** 3 · **Points** 5 · **Priority** Must

> As a **student, parent or colleague**, I want **a directory of academic staff with contact info, office hours and courses**, so that **I know how and when to reach them**.

**Acceptance criteria**

- [x] Search by name/title/e-mail and filter by department
- [x] Each card shows e-mail, phone, office, office hours, current courses
- [x] Students can request a meeting or send a message from the card

**Change anticipation**

- *Anticipated change:* Public directory for external visitors
- *Design response:* Directory query is read-only and can be exposed via API

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/staff/directory`

#### US-39 · Staff records

**Sprint** 3 · **Points** 3 · **Priority** Must

> As a **HR officer**, I want **to create and update staff records**, so that **the directory is accurate**.

**Acceptance criteria**

- [x] New staff get a login and employee number
- [x] Staff type from lookup
- [x] Custom attributes via EAV

**Change anticipation**

- *Anticipated change:* New HR fields (ORCID, LinkedIn)
- *Design response:* Staff is a hybrid EAV entity

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/staff/new`

#### US-40 · Manage office hours

**Sprint** 3 · **Points** 2 · **Priority** Must

> As a **professor or TA**, I want **to publish my weekly office hours**, so that **students know when to visit**.

**Acceptance criteria**

- [x] Day 0-6, end after start (BR-50)
- [x] Only the staff member or HR can edit

**Change anticipation**

- *Anticipated change:* Online office hours
- *Design response:* location free text accepts links

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/staff/<id>`

#### US-41 · TA duty board

**Sprint** 3 · **Points** 5 · **Priority** Should

> As a **professor**, I want **to assign duties to the TAs of my sections and TAs to update their status**, so that **TA responsibilities are clear**.

**Acceptance criteria**

- [x] Duty only for a TA assigned to that section (BR-51)
- [x] TA sees all duties and updates status
- [x] Instructor notified when done

**Change anticipation**

- *Anticipated change:* Hour budgets per TA
- *Design response:* hours column already stored

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/staff/ta`

### E8 - Performance tracking

_Track staff performance, publish faculty research, manage professional development activities._

#### US-42 · Performance reviews

**Sprint** 3 · **Points** 5 · **Priority** Must

> As a **HR officer**, I want **to record yearly reviews (teaching, research, service)**, so that **staff performance is tracked**.

**Acceptance criteria**

- [x] Scores 1-5; overall computed by the DB
- [x] One review per staff per period (BR-52)
- [x] No self-review (BR-53)
- [x] Overview with publications, PD hours and last score

**Change anticipation**

- *Anticipated change:* New review dimensions
- *Design response:* New dimensions can be EAV attributes on staff

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/staff/performance`

#### US-43 · Publish faculty research

**Sprint** 3 · **Points** 3 · **Priority** Must

> As a **professor**, I want **to publish my publications**, so that **research is visible to the community**.

**Acceptance criteria**

- [x] Publication type from lookup; DOI unique
- [x] Public list searchable; private drafts only visible to the author

**Change anticipation**

- *Anticipated change:* Integration with ORCID/Scopus
- *Design response:* DOI stored; ORCID on staff via EAV

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/staff/research`

#### US-44 · Professional development

**Sprint** 3 · **Points** 3 · **Priority** Should

> As a **staff member**, I want **to plan and record training activities**, so that **my development is documented**.

**Acceptance criteria**

- [x] Activities with provider, dates (end >= start), hours and status
- [x] HR sees all activities

**Change anticipation**

- *Anticipated change:* Mandatory training plans
- *Design response:* Status workflow extendable

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/staff/development`

### E9 - Payroll and HR integration

_Simplified interface to access payroll information, manage leave requests and view benefits._

#### US-45 · Payroll self-service

**Sprint** 3 · **Points** 3 · **Priority** Must

> As a **staff member**, I want **to see my payroll history and payslips**, so that **I do not have to ask HR**.

**Acceptance criteria**

- [x] Net = gross + allowances - deductions (DB generated)
- [x] Deductions <= gross + allowances (BR-55)
- [x] Staff can only open their own payslips

**Change anticipation**

- *Anticipated change:* Tax rule changes
- *Design response:* Payroll is calculated by HR system; UMS stores results

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/staff/payroll`

#### US-46 · Import payroll from the HR system

**Sprint** 3 · **Points** 5 · **Priority** Must

> As a **HR officer**, I want **to import the monthly payroll export (CSV)**, so that **payroll data is integrated without retyping**.

**Acceptance criteria**

- [x] Valid lines are upserted per staff/period (BR-54)
- [x] Invalid lines are reported with line numbers, valid ones still imported
- [x] Records are marked source = hr_import

**Change anticipation**

- *Anticipated change:* HR system will move to an API
- *Design response:* Import isolated in one function; source column

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/staff/payroll`

#### US-47 · Leave requests

**Sprint** 3 · **Points** 5 · **Priority** Must

> As a **staff member**, I want **to request leave and see my remaining balance**, so that **leave is managed transparently**.

**Acceptance criteria**

- [x] Days computed by the DB; end >= start (BR-56)
- [x] Overlapping requests rejected (BR-57)
- [x] HR approves/rejects; no self-approval
- [x] Approval beyond yearly entitlement rejected (BR-58)

**Change anticipation**

- *Anticipated change:* Leave policy changes
- *Design response:* leave_type table holds entitlement

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/staff/leave`

#### US-48 · Benefits

**Sprint** 3 · **Points** 3 · **Priority** Should

> As a **staff member**, I want **to view and enrol in benefits**, so that **I know what I am entitled to**.

**Acceptance criteria**

- [x] Catalogue of benefits with provider
- [x] Enrol with coverage level or opt out
- [x] HR sees all enrolments

**Change anticipation**

- *Anticipated change:* New benefits
- *Design response:* benefit table

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/staff/benefits`


## Community module

### E10 - Parent-to-teacher communication

_Secure external-facing portal for parents to communicate with teachers, view their child's progress and receive announcements._

#### US-49 · Link and verify parents

**Sprint** 4 · **Points** 3 · **Priority** Must

> As a **registrar**, I want **to link parent accounts to students and verify the relationship**, so that **only real guardians see student data**.

**Acceptance criteria**

- [x] A parent can have several children and a child several guardians
- [x] Unverified links grant no access

**Change anticipation**

- *Anticipated change:* Sponsors/guardians other than parents
- *Design response:* relationship column + M:N table

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/community/guardians`

#### US-50 · Parent portal: child progress

**Sprint** 4 · **Points** 5 · **Priority** Must

> As a **parent**, I want **to see my child's courses, teachers and progress**, so that **I can support my child**.

**Acceptance criteria**

- [x] Only verified children are shown
- [x] Progress uses released grades only
- [x] Links to grades and transcript

**Change anticipation**

- *Anticipated change:* Attendance and behaviour reports
- *Design response:* Portal is composed of independent sections

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/community/parent`

#### US-51 · Secure parent-teacher messaging

**Sprint** 4 · **Points** 5 · **Priority** Must

> As a **parent**, I want **to message my child's teachers**, so that **communication is easy and private**.

**Acceptance criteria**

- [x] Parents can only contact teachers of their verified children (BR-62)
- [x] Only participants can read or post (BR-61)
- [x] Recipients are notified; unread counters

**Change anticipation**

- *Anticipated change:* Translation, attachments
- *Design response:* conversation/message model is channel-agnostic

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/community/messages`

### E11 - Student-to-staff communication

_Messaging and forum for students to ask questions, schedule meetings with professors and receive academic guidance._

#### US-52 · Student-staff messaging

**Sprint** 4 · **Points** 3 · **Priority** Must

> As a **student**, I want **to message academic staff**, so that **I get answers to my questions**.

**Acceptance criteria**

- [x] Students can start conversations with any academic staff
- [x] Threads with read status

**Change anticipation**

- *Anticipated change:* Group conversations
- *Design response:* conversation_participant supports N participants

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/community/messages`

#### US-53 · Request meetings with professors

**Sprint** 4 · **Points** 5 · **Priority** Must

> As a **student**, I want **to request a meeting slot shown next to the professor's office hours**, so that **I can get academic guidance**.

**Acceptance criteria**

- [x] Request with topic, time, duration (10-180), mode
- [x] Only the professor confirms/declines/completes; both can cancel
- [x] Both parties are notified

**Change anticipation**

- *Anticipated change:* Calendar integration
- *Design response:* requested_start stored as ISO datetime

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/community/meetings`

#### US-54 · Q&A and academic guidance forum

**Sprint** 4 · **Points** 5 · **Priority** Should

> As a **student**, I want **to ask questions per course or general guidance**, so that **everybody benefits from answers**.

**Acceptance criteria**

- [x] Threads per course or general
- [x] Staff or author marks an accepted answer which resolves the thread (BR-63)

**Change anticipation**

- *Anticipated change:* Moderation, voting
- *Design response:* forum_post can gain a votes table

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/community/forum`

### E12 - Announcements and events

_Centralised hub for university-wide announcements, upcoming events and important deadlines._

#### US-55 · Targeted announcements

**Sprint** 4 · **Points** 5 · **Priority** Must

> As a **registrar or lecturer**, I want **to post announcements to everyone, a role, a department or a course section**, so that **the right people are informed**.

**Acceptance criteria**

- [x] Priority, pinning, scheduled publish and expiry (expiry after publish, BR-64)
- [x] Users only see announcements targeted to them
- [x] Lecturers can target only their own sections

**Change anticipation**

- *Anticipated change:* New audiences (programs, year groups)
- *Design response:* Audience columns nullable = wildcard; new column per dimension

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/community/announcements`

#### US-56 · Events and deadlines calendar

**Sprint** 4 · **Points** 5 · **Priority** Must

> As a **member of the community**, I want **a calendar of events and important deadlines with RSVP**, so that **I never miss what matters**.

**Acceptance criteria**

- [x] Categories from lookup; deadlines marked
- [x] RSVP going/interested/not going; capacity enforced (BR-66)
- [x] Custom attributes via EAV

**Change anticipation**

- *Anticipated change:* Online events
- *Design response:* Event is a hybrid EAV entity

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/community/events`

#### US-57 · Urgent notifications

**Sprint** 4 · **Points** 2 · **Priority** Should

> As a **registrar**, I want **urgent announcements to notify every targeted user**, so that **critical information is seen immediately**.

**Acceptance criteria**

- [x] Urgent announcements create notifications for the target audience

**Change anticipation**

- *Anticipated change:* SMS/e-mail push
- *Design response:* notification table as outbox

**Tasks:** DB: tables, constraints/triggers and migration; Backend: routes and service logic; UI: templates and forms; Tests: automated tests for acceptance criteria and rules

**Implemented in:** `/community/announcements`


## Icebox - anticipated future items

Known-unknowns kept visible so that today's design does not block them (see 04_Change_Anticipation.md).

| ID | Item | Epic | Rough size | Why the current design is ready |
|---|---|---|---|---|
| FB-01 | Single sign-on (SAML/OIDC) with the university identity provider | E0 | 8 | auth isolated in app/auth.py; users keyed by username/e-mail |
| FB-02 | Native mobile app for students and parents | E13 | 13 | REST API (US-67) already exposes the core data |
| FB-03 | E-mail / SMS / push delivery of notifications | E0 | 5 | notification table acts as an outbox |
| FB-04 | Online tuition-fee payment | E2 | 13 | transcript_request/admission can reference a future payment table |
| FB-05 | Attendance tracking per class session | E6 | 8 | booking + section + enrollment already link students to sessions |
| FB-06 | Automatic timetable generation | E1 | 13 | rooms, capacities, sections and bookings are normalised inputs |
| FB-07 | Multi-language user interface (Arabic/English) | E0 | 8 | texts in templates; course language already stored via EAV |
| FB-08 | Multi-campus support | E1 | 5 | building table can gain a campus_id via migration |
| FB-09 | Waiting lists for full sections | E4 | 5 | enrollment.status CHECK can gain 'waitlisted' |
| FB-10 | File uploads for submissions and content | E6 | 5 | submission.content / learning_content.url can point to storage |
