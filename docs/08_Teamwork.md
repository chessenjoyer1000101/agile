# Teamwork — Scrum Team Charter & Working Agreement

> Replace the placeholder names (*Team Member 1…6*) with the real team members, here and in `scrum/backlog.py` (`TEAM`). Then run `python scrum/generate.py`.

## 1. Scrum team

| Role | Member | Responsibilities | Main ownership |
|---|---|---|---|
| Product Owner | Team Member 1 | Owns the vision and the Product Backlog; orders it by value; writes and accepts stories; represents stakeholders; decides on change requests | Backlog, Jira, acceptance |
| Scrum Master | Team Member 2 | Facilitates all events; coaches Scrum; removes impediments; keeps Jira and the burndown accurate; runs retrospectives | Process, CI health |
| Developer — Dev A | Team Member 3 | Facilities module (E1–E3), booking engine and DB triggers | `app/modules/facilities.py`, `003_facilities.sql` |
| Developer — Dev B | Team Member 4 | Curriculum module (E4–E6), LMS integration, assessments | `app/modules/curriculum.py`, `004_curriculum.sql` |
| Developer — Dev C | Team Member 5 | Platform & EAV engine (E0), Staff module (E7–E9) | `app/eav.py`, `002_eav.sql`, `app/modules/staff.py` |
| Developer — Dev D | Team Member 6 | Community module (E10–E12), UI/UX, test automation | `app/modules/community.py`, templates, `tests/` |

Ownership means "first point of contact", not exclusivity. Everyone reviews and changes everyone's code (collective ownership). EAV, migrations and tests are shared by all.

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

- **Branches:** `main` (protected) ← `feature/UMS-<key>-<slug>`, `fix/UMS-<key>-<slug>`, `docs/<slug>`.
- **Commits:** imperative, prefixed with the Jira key, e.g. `UMS-13 Prevent overlapping bookings (BR-12)`.
- **Pull requests:** use the template (`.github/pull_request_template.md`). At least **1 reviewer** who is not the author. CI must be green. Squash-merge.
- **Migrations:** one new numbered file per schema change. Never edit an applied migration. The PR description says whether the change is DDL or data-only.
- **Definition of Done checklist** is part of the PR template.
- **CI:** `.github/workflows/ci.yml` runs the full test-suite on Python 3.11–3.13 for every push and PR.

## 5. Collaboration & communication

| Need | Tool |
|---|---|
| Backlog, sprints, burndown | Jira (project UMS) |
| Code, reviews, CI | GitHub repository + Actions |
| Chat / quick questions | Team channel (Slack/Teams/WhatsApp) |
| Documentation | `docs/` in the repository (versioned with the code) |
| Decisions | PR descriptions + "Decisions" section in sprint review notes |

## 6. RACI (main deliverables)

| Deliverable | PO | SM | Dev A | Dev B | Dev C | Dev D |
|---|---|---|---|---|---|---|
| Product backlog & priorities | **A/R** | C | C | C | C | C |
| Sprint plans & burndown | C | **A/R** | C | C | C | C |
| Facilities module | A | I | **R** | C | C | C |
| Curriculum module | A | I | C | **R** | C | C |
| Staff module + EAV engine | A | I | C | C | **R** | C |
| Community module + UI + tests | A | I | C | C | C | **R** |
| Database architecture | C | I | R | R | **A/R** | R |
| Jira hygiene | C | **A/R** | R | R | R | R |
| Documentation | A | R | R | R | R | R |

R = responsible, A = accountable, C = consulted, I = informed.

## 7. Contribution log

Fill this in at the end of each sprint (story points completed per member, from Jira). It gives evidence of balanced teamwork.

| Member | S0 | S1 | S2 | S3 | S4 | S5 | Total | Reviews done |
|---|---|---|---|---|---|---|---|---|
| Team Member 1 (PO) | | | | | | | | |
| Team Member 2 (SM) | | | | | | | | |
| Team Member 3 | | | | | | | | |
| Team Member 4 | | | | | | | | |
| Team Member 5 | | | | | | | | |
| Team Member 6 | | | | | | | | |
