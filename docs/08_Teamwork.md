# Teamwork: Scrum Team Charter & Working Agreement

> Team of three. Roles and epic ownership are also recorded in `scrum/backlog.py` (`TEAM`, `OWNERS`) and appear in the sprint backlogs and on every Jira story (label `owner-…`).

## 1. Scrum team

| Role | Member | Responsibilities | Main ownership (story points) |
|---|---|---|---|
| Product Owner + Developer | AbdulRahman AlSaeed | Owns the vision and the Product Backlog with Ahmed; orders it by value; accepts stories; represents stakeholders; decides on change requests. Develops the platform (E0), the Staff module (E7–E9) and student-to-staff communication (E11) | `app/auth.py`, `app/db.py`, `app/modules/staff.py`, `005_staff.sql` (77 pts) |
| Scrum Master + Developer | Galal Shoeib | Facilitates all events; coaches Scrum; removes impediments; keeps the burndown accurate; runs retrospectives. Develops the Facilities module (E1–E3) and announcements & events (E12) | `app/modules/facilities.py`, `003_facilities.sql`, events/announcements (70 pts) |
| Developer | Ahmed Hesham | Designs and builds the EAV model (US-05 to US-07). Writes the backlog descriptions and runs Jira with the PO. Develops the Curriculum module (E4–E6), parent-to-teacher communication (E10), UI and test automation | `app/eav.py`, `002_eav.sql`, `app/modules/curriculum.py`, `004_curriculum.sql`, `tests/` (88 pts) |

Epic E13 (change requests, API, release hardening, 28 pts) is shared by all three. In a three-person team the PO and SM roles are combined with development; the PO never accepts their own stories alone, a second member reviews the PR first.

Ownership means "first point of contact", not exclusivity. Everyone reviews and changes everyone's code (collective ownership). Migrations and tests are shared by all.

## 2. Scrum events

| Event | When | Time-box | Output |
|---|---|---|---|
| Sprint Planning | Day 1 (Monday) | 2 h | Sprint goal, sprint backlog in Jira, tasks |
| Daily Scrum | Every working day, 10:00 | 15 min | Plan for the next 24 h, impediments raised |
| Backlog Refinement | Wednesday of each week | 1 h | Ready stories (DoR), estimates (Planning Poker), CR impact analysis |
| Sprint Review | Day 10 | 1 h | Increment demonstrated to stakeholders, feedback → CRs |
| Sprint Retrospective | Day 10 after the review | 45 min | 1–2 improvement actions added to the next sprint |

Review and retrospective outcomes for every sprint are in [03_Sprint_Plans.md](03_Sprint_Plans.md).

## 3. Working agreement

1. The sprint goal comes first. We swarm on the highest-priority unfinished story before starting a new one.
2. No story is Done without automated tests, passing CI and a reviewed PR (Definition of Done).
3. Business rules go into the database (constraint or trigger) **and** get a test.
4. Main is always releasable. We merge small PRs at least daily.
5. Blocked for more than 2 hours → say it in the team chat; the Scrum Master helps.
6. Disagreements on scope go to the PO; disagreements on technique are decided by the developers (spike if needed).
7. Retrospectives are blameless. We discuss the process, not people.
8. Jira is the single source of truth for status. Update it before the Daily Scrum.

## 4. Git workflow

- **Branches:** `main` (protected) ← `feature/SCRUM-<key>-<slug>`, `fix/SCRUM-<key>-<slug>`, `docs/<slug>`.
- **Commits:** imperative, prefixed with the Jira key, e.g. `SCRUM-13 Prevent overlapping bookings (BR-12)`.
- **Pull requests:** use the template (`.github/pull_request_template.md`). At least **1 reviewer** who is not the author. CI must be green. Squash-merge.
- **Migrations:** one new numbered file per schema change. Never edit an applied migration. The PR description says whether the change is DDL or data-only.
- **Definition of Done checklist** is part of the PR template.
- **CI:** `.github/workflows/ci.yml` runs the full test-suite on Python 3.11–3.13 for every push and PR.

## 5. Collaboration & communication

| Need | Tool |
|---|---|
| Backlog, sprints, burndown | Jira project SCRUM: https://chessaccountako1.atlassian.net/jira/software/projects/SCRUM/boards/1 |
| Code, reviews, CI | GitHub repository + Actions |
| Chat / quick questions | Team channel (Slack/Teams/WhatsApp) |
| Documentation | `docs/` in the repository (versioned with the code) |
| Decisions | PR descriptions + "Decisions" section in sprint review notes |

## 6. RACI (main deliverables)

| Deliverable | AbdulRahman (PO) | Galal (SM) | Ahmed |
|---|---|---|---|
| Product backlog & story descriptions | **A/R** | C | **R** |
| Sprint plans & burndown | C | **A/R** | C |
| Facilities module | A | **R** | C |
| Curriculum module | A | C | **R** |
| EAV model (engine, designer, custom types) | A | C | **R** |
| Staff module | **A/R** | C | C |
| Community module | A | R (events) | **R** |
| UI & automated tests | A | R | **R** |
| Database architecture | **A/R** | R | R |
| Jira (import and hygiene) | **A/R** | C | **R** |
| Team charter & documentation | **A/R** | R | **R** |

R = responsible, A = accountable, C = consulted, I = informed.

## 7. Contribution log

Story points of the stories each member owned, taken from the backlog (`scrum/backlog.py`, `OWNERS`). Sprint 5 (28 pts: change requests, REST API and release) was shared by all three.

| Member | S0 | S1 | S2 | S3 | S4 | S5 | Owned total |
|---|---|---|---|---|---|---|---|
| AbdulRahman AlSaeed (PO) | 22 | - | - | 42 | 13 | shared | 77 |
| Galal Shoeib (SM) | - | 58 | - | - | 12 | shared | 70 |
| Ahmed Hesham | 18 | - | 57 | - | 13 | shared | 88 |
| **Team** | 40 | 58 | 57 | 42 | 38 | 28 | **263** |
