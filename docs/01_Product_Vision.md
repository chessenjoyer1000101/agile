# Product Vision — University Management System (UMS)

## Vision statement

> **For** students, parents, academic and administrative staff of the university,
> **who** today juggle paper forms, e-mails and disconnected tools,
> **UMS is** a centralised web platform
> **that** streamlines administrative and academic processes and improves communication.
> **Unlike** separate point solutions, UMS covers facilities, curriculum, staff and community in one system. Its database is designed to absorb change: new attributes and new business objects are added without schema changes.

## Goals and success measures

| Goal | Measure | How it is met in v1.0 |
|---|---|---|
| Digitise paper processes | Admissions, transcripts, leave, payroll, bookings handled online | Facilities, Staff modules |
| One source of truth | Each fact stored once, rules enforced centrally | 65 normalised tables, 40+ DB business rules |
| Better communication | Parents, students and staff reach each other securely | Community module |
| Adapt fast to change | New data requirement delivered without a release | EAV + lookups; 11 CRs absorbed without DDL |

## Stakeholders and personas

| Persona | Role(s) | Main needs | Modules |
|---|---|---|---|
| **Sara**, CS student | student | choose electives, follow content, take quizzes, see grades, book study rooms, contact professors | Curriculum, Community, Facilities |
| **Ahmed**, Sara's father | parent | see his daughter's progress, talk to her teachers, receive announcements | Community (external-facing) |
| **Dr. Smith**, professor | professor | teach sections, publish content, create and grade assessments, manage TAs, office hours, research | Curriculum, Staff |
| **Omar**, TA | ta | see duties, help grade, publish office hours | Staff, Curriculum |
| **Rami**, registrar | registrar | student records, admissions, transcripts, catalogue, guardian verification, announcements | Facilities, Curriculum, Community |
| **Farah**, facilities manager | facilities | rooms, booking approvals, maintenance, resources | Facilities |
| **Hana**, HR officer | hr | staff records, payroll import, leave approval, reviews, benefits | Staff |
| **Alice**, administrator | admin | users & roles, EAV designer, lookups, audit | Platform |

## Scope: the four product areas

| # | Module | Features | Epics |
|---|---|---|---|
| 1 | **Facilities** | classroom & lab management · administrative office automation · resource allocation | E1–E3 |
| 2 | **Curriculum** | core & elective subject management · technology (LMS) integration · assessment & evaluation | E4–E6 |
| 3 | **Staff** | professor & TA management · performance tracking · payroll & HR integration | E7–E9 |
| 4 | **Community** | parent-to-teacher · student-to-staff · announcements & events | E10–E12 |
| — | Platform | auth, roles, EAV engine, migrations, notifications, API | E0, E13 |

Out of scope for v1.0 (kept in the icebox): SSO, mobile app, payments, attendance, timetabling, multi-language UI.

## Approach

The project uses Scrum with 6 two-week sprints:
- Sprint 0: foundation
- Sprints 1–4: one module each
- Sprint 5: change requests, API and release

See [03_Sprint_Plans.md](03_Sprint_Plans.md) and [08_Teamwork.md](08_Teamwork.md).

## Architecture overview

```
 Browser ──► Flask (app/) ──► blueprints: facilities | curriculum | staff | community | admin | api
                │                │
                │                ├── app/eav.py       EAV service (metadata, typed values, validation, search)
                │                ├── app/services.py  grading, transcripts, access rules
                │                └── app/auth.py      login, roles, decorators
                ▼
          SQLite database  ◄── database/migrations/001..007 (versioned)  ◄── database/seed.py (demo data)
          (constraints + 57 triggers enforce the business rules)
```
Technology: Python 3.11+, Flask 3, SQLite 3.35+, Jinja templates, pytest, GitHub Actions.
