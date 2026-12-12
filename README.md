# University Management System (UMS) — Agile Software Engineering Project

A university management system built with **Scrum**. It is a centralised web platform covering four product areas: **Facilities, Curriculum, Staff and Community**. The database is built for change: an **EAV (Entity-Attribute-Value) model**, data-driven code lists and versioned migrations.

[![CI](https://github.com/chessenjoyer1000101/agile/actions/workflows/ci.yml/badge.svg)](https://github.com/chessenjoyer1000101/agile/actions/workflows/ci.yml)

---

## Quick start

```bash
pip install -r requirements.txt
python run.py                       # creates + migrates + seeds instance/ums.sqlite3, serves http://localhost:5000
python -m pytest -q                 # 49 automated tests
```

Other commands:

```bash
flask --app run init-db             # (re)apply migrations and load demo data
flask --app run migrate             # apply pending migrations only
python scrum/generate.py            # regenerate backlog docs + Jira import from scrum/backlog.py
```

### Demo accounts (password: `password`)

| Username | Role | Try |
|---|---|---|
| `admin` | Administrator | Admin → EAV designer, users & roles, lookups, schema |
| `registrar` | Registrar | students, admissions, transcripts, course catalogue, guardian links, announcements |
| `facilities` | Facilities manager | rooms, booking approvals, maintenance, resources |
| `hr.hana` | HR | staff records, payroll CSV import, leave approval, reviews |
| `prof.smith`, `prof.nour` | Professors | sections, LMS, content, assessments & grading, TA duties, office hours, research |
| `ta.omar` | Teaching assistant | TA duties, grading |
| `student.sara`, `student.youssef`, `student.mona` | Students | my program (core/electives), quizzes, grades, room booking, messages, meetings, forum |
| `parent.ahmed` | Parent of Sara | parent portal, messaging Sara's teachers |

The public admission form is at `/facilities/admissions/apply`.

---

## How the project meets the evaluation criteria

| Criterion (marks) | Where to look |
|---|---|
| **Git repository** (2) | This repository: clear structure, history committed per sprint/module, CI (`.github/workflows/ci.yml`), PR template, [CONTRIBUTING.md](CONTRIBUTING.md), branch & commit conventions in [docs/08_Teamwork.md](docs/08_Teamwork.md#4-git-workflow) |
| **Complete backlog description for all sprints** (3) | [docs/02_Product_Backlog.md](docs/02_Product_Backlog.md): 14 epics, 69 user stories (role/goal/benefit, acceptance criteria, points, MoSCoW priority, tasks, implementation link), DoR & DoD. [docs/03_Sprint_Plans.md](docs/03_Sprint_Plans.md): 6 sprints with goal, capacity, sprint backlog, burndown, review and retrospective |
| **Change anticipation in backlog** (3) | [docs/04_Change_Anticipation.md](docs/04_Change_Anticipation.md): *Anticipated change / Design response* on every story, volatility per epic, 15% change buffer, change process, **change-request log (12 CRs)**, backlog evolution, icebox of anticipated items |
| **Complete implementation of the requirements** (3) | All 12 features of the 4 modules work in the app (table below), covered by 49 tests |
| **Change anticipation in database architecture, covering all the rules** (3) | [docs/05_Database_Architecture.md](docs/05_Database_Architecture.md): ER diagrams, normalisation (BCNF), entity/referential/domain integrity, **all 40+ business rules with their enforcement mechanism and test**, change-anticipation matrix, migration strategy. Migration `007` delivers 9 CRs with **zero DDL** |
| **All backlog items added to Jira** (3) | Live board: [SCRUM project on Jira](https://chessaccountako1.atlassian.net/jira/software/projects/SCRUM/boards/1) (6 sprints, 14 epics, 79 stories, 267 sub-tasks, pushed with the script below). [jira/jira_import.csv](jira/jira_import.csv) (360 issues: epics, stories, sub-tasks, sprints, points, labels) and [jira/push_to_jira.py](jira/push_to_jira.py) (REST API); guide in [docs/07_Jira_Guide.md](docs/07_Jira_Guide.md) |
| **Implement the EAV model** (5) | [docs/06_EAV_Model.md](docs/06_EAV_Model.md), `database/migrations/002_eav.sql` (typed value tables, 8 integrity rules in triggers, history, unified view), `app/eav.py` (service), EAV designer UI, dynamic forms/lists/filters in every module, pure-EAV entity types with generic CRUD, REST API, `tests/test_eav.py` |
| **Teamwork** (3) | [docs/08_Teamwork.md](docs/08_Teamwork.md): roles, events, working agreement, Git workflow, RACI, contribution log |

## Requirements → implementation

| Module | Requirement | Implemented as | URL |
|---|---|---|---|
| Facilities | Classroom & laboratory management | room catalogue with EAV features; availability search (time, capacity, features); single/weekly bookings with no double-booking; approval workflow; maintenance reporting & tracking; usage report (hours booked, utilisation, occupancy per room) | `/facilities/rooms`, `/facilities/bookings`, `/facilities/maintenance`, `/facilities/usage` |
| | Administrative office automation | student records; public online admission → review → auto-created student; transcripts with GPA; transcript requests | `/facilities/students`, `/facilities/admissions`, `/facilities/transcript-requests` |
| | Resource allocation | inventory (equipment, licences…) with stock; allocation to department/staff/student with stock control; returns; "my resources" | `/facilities/resources` |
| Curriculum | Core & elective subject management | catalogue; core/elective per program; prerequisites; sections; student "my program" with enrol/drop | `/curriculum/catalog`, `/curriculum/my-program` |
| | Technology integration | LMS link per section (Moodle/Canvas/Blackboard/Google Classroom), sync, JSON export feed; multimedia content by week | `/curriculum/sections/<id>`, `/api/lms/sections/<id>/export` |
| | Assessment & evaluation | assignments/exams with weights ≤ 100%; auto-graded quizzes; online submission; grading + feedback; grade release; final letter grades; secure grade view | `/curriculum/assessments/<id>`, `/curriculum/grades` |
| Staff | Professor & TA management | directory with contact, office hours, assigned courses; staff records; TA duty board | `/staff/directory`, `/staff/ta` |
| | Performance tracking | performance reviews; public research publications; professional development | `/staff/performance`, `/staff/research`, `/staff/development` |
| | Payroll & HR integration | payslips; HR CSV payroll import; leave requests with balance & approval; benefits | `/staff/payroll`, `/staff/leave`, `/staff/benefits` |
| Community | Parent-to-teacher communication | verified guardian links; parent portal with child progress; secure messaging with child's teachers | `/community/parent`, `/community/messages` |
| | Student-to-staff communication | messaging; meeting requests next to office hours; Q&A forum with accepted answers | `/community/messages`, `/community/meetings`, `/community/forum` |
| | Announcements & events | targeted announcements (role/department/section, priority, pin, schedule, expiry, urgent notifications); events & deadlines with RSVP | `/community/announcements`, `/community/events` |

## Repository structure

```
app/                    Flask application
  __init__.py           app factory, error handling (DB rule violations → friendly messages)
  auth.py               login, roles, access decorators
  db.py                 connection, versioned migration runner, helpers
  eav.py                EAV service (metadata, typed values, validation, search, history)
  services.py           grading, transcripts, access rules
  modules/              facilities | curriculum | staff | community | admin | api | main
  templates/, static/   Jinja templates (one macro renders any EAV attribute set), CSS
database/
  migrations/001..007   versioned schema (one per sprint) — 007 = change requests, data only
  seed.py               demo data
scrum/backlog.py        single source of truth of the Product Backlog
scrum/generate.py       → docs/02, docs/03, jira/jira_import.csv, jira/backlog.json
jira/                   Jira CSV import + REST API push script
docs/                   vision, backlog, sprints, change anticipation, DB architecture, EAV, Jira, teamwork
tests/                  49 pytest tests (rules, EAV, workflows, every page × every role)
```

## Documentation

1. [Product vision](docs/01_Product_Vision.md)
2. [Product backlog](docs/02_Product_Backlog.md)
3. [Sprint plans, reviews & retrospectives](docs/03_Sprint_Plans.md)
4. [Change anticipation in the backlog](docs/04_Change_Anticipation.md)
5. [Database architecture & rules](docs/05_Database_Architecture.md)
6. [EAV model](docs/06_EAV_Model.md)
7. [Jira guide](docs/07_Jira_Guide.md)
8. [Teamwork](docs/08_Teamwork.md)
9. [Discussion guide](docs/09_Discussion_Guide.md)
