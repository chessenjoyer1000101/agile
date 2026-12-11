# Sprint Plans, Reviews and Retrospectives - University Management System (UMS)

> Generated from `scrum/backlog.py`. Sprints are 2 weeks (10 working days). Events: Sprint Planning (day 1), Daily Scrum (15 min), Backlog Refinement (Wednesday), Sprint Review and Retrospective (day 10).

## Scrum team

| Role | Member | Responsibilities |
|---|---|---|
| Product Owner + Developer | AbdulRahman AlSaeed | Owns and orders the Product Backlog with Ahmed, accepts stories, decides on change requests; develops the platform (E0), the Staff module (E7-E9) and student-to-staff communication (E11) |
| Scrum Master + Developer | Galal Shoeib | Facilitates events, removes impediments, keeps the burndown accurate; develops the Facilities module (E1-E3) and announcements & events (E12) |
| Developer | Ahmed Hesham | Designs and builds the EAV model (US-05 to US-07); writes the backlog and runs Jira with the PO; develops the Curriculum module (E4-E6), parent-to-teacher communication (E10), UI and test automation |

## Release plan

| Sprint | Dates | Goal (short) | Committed pts | Velocity |
|---|---|---|---|---|
| 0 | 2026-09-28 -> 2026-10-09 | Walking skeleton | 40 | 40 |
| 1 | 2026-10-12 -> 2026-10-23 | Facilities module | 58 | 58 |
| 2 | 2026-10-26 -> 2026-11-06 | Curriculum module | 57 | 57 |
| 3 | 2026-11-09 -> 2026-11-20 | Staff module | 42 | 42 |
| 4 | 2026-11-23 -> 2026-12-04 | Community module | 38 | 38 |
| 5 | 2026-12-07 -> 2026-12-18 | Absorb all change requests collected in reviews without schema changes, expose the REST API, harden with automated tests and release v1.0. | 28 | 28 |

Total delivered: **263 points** - average velocity **43.8 points/sprint**.

## UMS Sprint 0 (2026-09-28 -> 2026-10-09)

**Sprint goal:** Walking skeleton: repository, CI, authentication with multi-role access, versioned migrations and a working EAV engine so that every later module can be extended without schema changes.

**Capacity:** 46 pts (incl. ~15% buffer for change requests and bugs) · **Committed:** 40 pts

### Sprint backlog

| ID | Story | Pts | Owner | Tasks | Status |
|---|---|---|---|---|---|
| US-01 | Project repository, branching strategy and CI | 3 | AbdulRahman AlSaeed | 4 | Done |
| US-02 | Secure login and role-based access | 5 | AbdulRahman AlSaeed | 4 | Done |
| US-03 | Users with multiple roles | 3 | AbdulRahman AlSaeed | 4 | Done |
| US-04 | Versioned database migrations | 3 | AbdulRahman AlSaeed | 4 | Done |
| US-05 | EAV engine with typed values | 8 | Ahmed Hesham | 4 | Done |
| US-06 | EAV attribute designer | 5 | Ahmed Hesham | 4 | Done |
| US-07 | Custom entity types (pure EAV) with generic screens | 5 | Ahmed Hesham | 4 | Done |
| US-08 | Admin-managed lookup lists | 2 | AbdulRahman AlSaeed | 4 | Done |
| US-09 | Audit log and in-app notifications | 3 | AbdulRahman AlSaeed | 4 | Done |
| US-10 | Role-based dashboard | 3 | AbdulRahman AlSaeed | 4 | Done |

### Burndown (ideal remaining story points per day)

| Day | 28 Sep | 29 Sep | 30 Sep | 01 Oct | 02 Oct | 05 Oct | 06 Oct | 07 Oct | 08 Oct | 09 Oct |
|---|---|---|---|---|---|---|---|---|---|---|
| Ideal | 36 | 32 | 28 | 24 | 20 | 16 | 12 | 8 | 4 | 0 |

_Actual burndown: export from the Jira sprint report (Reports -> Burndown chart)._

### Sprint Review

Demoed login for all roles, adding a custom attribute to Room from the EAV designer and seeing it on forms immediately. PO accepted all stories; stakeholders asked for room features (smart board, accessibility) -> recorded as CR-01.

### Retrospective

- **Went well:** Pairing on the EAV engine; agreeing the DoD early.
- **To improve:** Stories were too big at first (EAV = 13 pts) - split into engine/designer/custom types.
- **Action item:** Split any story > 8 pts during refinement; refinement session every Wednesday.

## UMS Sprint 1 (2026-10-12 -> 2026-10-23)

**Sprint goal:** Facilities module: staff and students can find free rooms, book them without double-booking, report maintenance; the registrar digitises student records, admissions and transcripts; resources are allocated with stock control.

**Capacity:** 66 pts (incl. ~15% buffer for change requests and bugs) · **Committed:** 58 pts

### Sprint backlog

| ID | Story | Pts | Owner | Tasks | Status |
|---|---|---|---|---|---|
| US-11 | Room and lab catalogue | 3 | Galal Shoeib | 4 | Done |
| US-12 | Room availability search | 5 | Galal Shoeib | 4 | Done |
| US-13 | Reserve rooms for classes and events | 8 | Galal Shoeib | 4 | Done |
| US-14 | Booking approval workflow and usage tracking | 3 | Galal Shoeib | 4 | Done |
| US-15 | Report and track maintenance issues | 5 | Galal Shoeib | 4 | Done |
| US-16 | Student records management | 5 | Galal Shoeib | 4 | Done |
| US-17 | Online admission application | 5 | Galal Shoeib | 4 | Done |
| US-18 | Admission review and decision | 5 | Galal Shoeib | 4 | Done |
| US-19 | Generate transcripts | 5 | Galal Shoeib | 4 | Done |
| US-20 | Transcript request workflow | 3 | Galal Shoeib | 4 | Done |
| US-21 | Resource inventory | 3 | Galal Shoeib | 4 | Done |
| US-22 | Allocate resources | 5 | Galal Shoeib | 4 | Done |
| US-23 | Track allocations and returns | 3 | Galal Shoeib | 4 | Done |

### Burndown (ideal remaining story points per day)

| Day | 12 Oct | 13 Oct | 14 Oct | 15 Oct | 16 Oct | 19 Oct | 20 Oct | 21 Oct | 22 Oct | 23 Oct |
|---|---|---|---|---|---|---|---|---|---|---|
| Ideal | 52 | 46 | 41 | 35 | 29 | 23 | 17 | 12 | 6 | 0 |

_Actual burndown: export from the Jira sprint report (Reports -> Burndown chart)._

### Sprint Review

Registrar processed a real admission end-to-end (apply -> accept -> student account -> transcript). Facilities asked for licence keys/expiry on software resources -> CR-02. Medicine faculty asked for entrance-exam score on applications -> CR-03.

### Retrospective

- **Went well:** Database triggers caught double bookings that UI checks missed during testing.
- **To improve:** Late merge conflicts in seed data.
- **Action item:** Each developer owns a seed section; merge to main at least daily.

## UMS Sprint 2 (2026-10-26 -> 2026-11-06)

**Sprint goal:** Curriculum module: a student can see core subjects, choose electives respecting prerequisites, follow LMS content, take auto-graded quizzes and securely view released grades.

**Capacity:** 66 pts (incl. ~15% buffer for change requests and bugs) · **Committed:** 57 pts

### Sprint backlog

| ID | Story | Pts | Owner | Tasks | Status |
|---|---|---|---|---|---|
| US-24 | Course catalogue | 3 | Ahmed Hesham | 4 | Done |
| US-25 | Program structure: core and elective | 5 | Ahmed Hesham | 4 | Done |
| US-26 | Prerequisites | 3 | Ahmed Hesham | 4 | Done |
| US-27 | Schedule course sections | 3 | Ahmed Hesham | 4 | Done |
| US-28 | View core subjects and select electives | 5 | Ahmed Hesham | 4 | Done |
| US-29 | LMS integration per section | 5 | Ahmed Hesham | 4 | Done |
| US-30 | Multimedia learning content | 3 | Ahmed Hesham | 4 | Done |
| US-31 | LMS export feed (API) | 3 | Ahmed Hesham | 4 | Done |
| US-32 | Create assessments | 5 | Ahmed Hesham | 4 | Done |
| US-33 | Online auto-graded quizzes | 8 | Ahmed Hesham | 4 | Done |
| US-34 | Submit assignments online | 3 | Ahmed Hesham | 4 | Done |
| US-35 | Grade with feedback | 3 | Ahmed Hesham | 4 | Done |
| US-36 | Secure grade release and viewing | 5 | Ahmed Hesham | 4 | Done |
| US-37 | Final grade computation | 3 | Ahmed Hesham | 4 | Done |

### Burndown (ideal remaining story points per day)

| Day | 26 Oct | 27 Oct | 28 Oct | 29 Oct | 30 Oct | 02 Nov | 03 Nov | 04 Nov | 05 Nov | 06 Nov |
|---|---|---|---|---|---|---|---|---|---|---|
| Ideal | 51 | 46 | 40 | 34 | 28 | 23 | 17 | 11 | 6 | 0 |

_Actual burndown: export from the Jira sprint report (Reports -> Burndown chart)._

### Sprint Review

Professor ran a quiz with the CS305 class; grades released and visible only to each student. Accreditation office requested teaching language & accreditation code per course -> CR-04.

### Retrospective

- **Went well:** Weight rule (<=100%) enforced in DB removed a class of grading bugs.
- **To improve:** Quiz UX tested late.
- **Action item:** Invite one real student to every Sprint Review; UI review on day 7.

## UMS Sprint 3 (2026-11-09 -> 2026-11-20)

**Sprint goal:** Staff module: a single directory of academic staff with office hours and courses, TA duty tracking, performance & research tracking, and self-service payroll, leave and benefits integrated with HR.

**Capacity:** 48 pts (incl. ~15% buffer for change requests and bugs) · **Committed:** 42 pts

### Sprint backlog

| ID | Story | Pts | Owner | Tasks | Status |
|---|---|---|---|---|---|
| US-38 | Academic staff directory | 5 | AbdulRahman AlSaeed | 4 | Done |
| US-39 | Staff records | 3 | AbdulRahman AlSaeed | 4 | Done |
| US-40 | Manage office hours | 2 | AbdulRahman AlSaeed | 4 | Done |
| US-41 | TA duty board | 5 | AbdulRahman AlSaeed | 4 | Done |
| US-42 | Performance reviews | 5 | AbdulRahman AlSaeed | 4 | Done |
| US-43 | Publish faculty research | 3 | AbdulRahman AlSaeed | 4 | Done |
| US-44 | Professional development | 3 | AbdulRahman AlSaeed | 4 | Done |
| US-45 | Payroll self-service | 3 | AbdulRahman AlSaeed | 4 | Done |
| US-46 | Import payroll from the HR system | 5 | AbdulRahman AlSaeed | 4 | Done |
| US-47 | Leave requests | 5 | AbdulRahman AlSaeed | 4 | Done |
| US-48 | Benefits | 3 | AbdulRahman AlSaeed | 4 | Done |

### Burndown (ideal remaining story points per day)

| Day | 09 Nov | 10 Nov | 11 Nov | 12 Nov | 13 Nov | 16 Nov | 17 Nov | 18 Nov | 19 Nov | 20 Nov |
|---|---|---|---|---|---|---|---|---|---|---|
| Ideal | 38 | 34 | 29 | 25 | 21 | 17 | 13 | 8 | 4 | 0 |

_Actual burndown: export from the Jira sprint report (Reports -> Burndown chart)._

### Sprint Review

HR imported the monthly payroll CSV from the HR system; staff saw their payslips. HR requested ORCID iD and LinkedIn on staff profiles -> CR-05 (delivered via EAV in 10 minutes, no deployment).

### Retrospective

- **Went well:** CSV import with per-line error report impressed HR.
- **To improve:** Leave-balance rule had an edge case with generated columns.
- **Action item:** Every business rule gets an automated DB test before the story is Done.

## UMS Sprint 4 (2026-11-23 -> 2026-12-04)

**Sprint goal:** Community module: parents follow their child's progress and message teachers securely; students message staff, request meetings and ask questions in a forum; everyone receives targeted announcements and event information.

**Capacity:** 44 pts (incl. ~15% buffer for change requests and bugs) · **Committed:** 38 pts

### Sprint backlog

| ID | Story | Pts | Owner | Tasks | Status |
|---|---|---|---|---|---|
| US-49 | Link and verify parents | 3 | Ahmed Hesham | 4 | Done |
| US-50 | Parent portal: child progress | 5 | Ahmed Hesham | 4 | Done |
| US-51 | Secure parent-teacher messaging | 5 | Ahmed Hesham | 4 | Done |
| US-52 | Student-staff messaging | 3 | AbdulRahman AlSaeed | 4 | Done |
| US-53 | Request meetings with professors | 5 | AbdulRahman AlSaeed | 4 | Done |
| US-54 | Q&A and academic guidance forum | 5 | AbdulRahman AlSaeed | 4 | Done |
| US-55 | Targeted announcements | 5 | Galal Shoeib | 4 | Done |
| US-56 | Events and deadlines calendar | 5 | Galal Shoeib | 4 | Done |
| US-57 | Urgent notifications | 2 | Galal Shoeib | 4 | Done |

### Burndown (ideal remaining story points per day)

| Day | 23 Nov | 24 Nov | 25 Nov | 26 Nov | 27 Nov | 30 Nov | 01 Dec | 02 Dec | 03 Dec | 04 Dec |
|---|---|---|---|---|---|---|---|---|---|---|
| Ideal | 34 | 30 | 27 | 23 | 19 | 15 | 11 | 8 | 4 | 0 |

_Actual burndown: export from the Jira sprint report (Reports -> Burndown chart)._

### Sprint Review

Parent persona tested the portal; message privacy verified. Student Affairs asked to register student clubs and Lab Safety asked for inspection records -> CR-08 (new business objects, pure EAV). Events need online meeting links -> CR-07.

### Retrospective

- **Went well:** Reused notification + EAV components - velocity stayed stable.
- **To improve:** Announcement targeting rules were ambiguous.
- **Action item:** Write acceptance criteria as Given/When/Then for all rule-heavy stories.

## UMS Sprint 5 (2026-12-07 -> 2026-12-18)

**Sprint goal:** Absorb all change requests collected in reviews without schema changes, expose the REST API, harden with automated tests and release v1.0.

**Capacity:** 32 pts (incl. ~15% buffer for change requests and bugs) · **Committed:** 28 pts

### Sprint backlog

| ID | Story | Pts | Owner | Tasks | Status |
|---|---|---|---|---|---|
| US-58 | CR-01 Room features | 2 | All | 3 | Done |
| US-59 | CR-02 Licence data | 2 | All | 3 | Done |
| US-60 | CR-03 Medicine admission data | 2 | All | 3 | Done |
| US-61 | CR-04 Course language & accreditation | 2 | All | 3 | Done |
| US-62 | CR-05 ORCID & LinkedIn | 1 | All | 3 | Done |
| US-63 | CR-06 Student emergency contact & scholarship | 1 | All | 3 | Done |
| US-64 | CR-07 Online event link | 1 | All | 3 | Done |
| US-65 | CR-08 Student clubs & lab safety inspections | 3 | All | 3 | Done |
| US-66 | CR-09 New room and resource types | 1 | All | 3 | Done |
| US-67 | REST API for integrations | 5 | All | 4 | Done |
| US-68 | Automated test suite | 5 | All | 4 | Done |
| US-69 | Documentation and release v1.0 | 3 | All | 4 | Done |

### Burndown (ideal remaining story points per day)

| Day | 07 Dec | 08 Dec | 09 Dec | 10 Dec | 11 Dec | 14 Dec | 15 Dec | 16 Dec | 17 Dec | 18 Dec |
|---|---|---|---|---|---|---|---|---|---|---|
| Ideal | 25 | 22 | 20 | 17 | 14 | 11 | 8 | 6 | 3 | 0 |

_Actual burndown: export from the Jira sprint report (Reports -> Burndown chart)._

### Sprint Review

All 9 change requests delivered as data-only migration 007 (zero DDL). 49 automated tests green in CI. v1.0 released to stakeholders.

### Retrospective

- **Went well:** Change anticipation paid off: CRs cost 1-3 points each instead of schema rework.
- **To improve:** Documentation was left to the end.
- **Action item:** For the next release add docs to the Definition of Done of every story.

