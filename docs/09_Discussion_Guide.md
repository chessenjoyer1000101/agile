# Project Discussion Guide

A study sheet for the oral discussion: what the project is, how each part works in plain words, what to open for the instructor, and likely questions with answers.

---

## 1. The project in one minute

We built a **University Management System (UMS)**: one website where everyone at a university does their work.

| Who | Can do |
|---|---|
| Students | Choose courses, take quizzes, see grades, book rooms, message professors |
| Parents | See their child's progress, message teachers |
| Professors and TAs | Teach and grade |
| Registrar | Admissions, student records, transcripts |
| HR | Payroll and leave |
| Facilities | Rooms and equipment |

The brief splits the system into **4 modules**: Facilities, Curriculum, Staff and Community. Each module has 3 features, 12 features in total.

We built it with **Scrum** in **6 sprints of 2 weeks** (28 Sep – 18 Dec 2026). Every sprint ended with working software we could demo.

The most important technical idea is that **the system is built to change**. New requirements kept arriving during the project, and most of them needed **no database redesign**, thanks to the **EAV model** (explained in section 4).

**Technology:**

| Part | Choice |
|---|---|
| Language and web framework | Python + Flask |
| Database | SQLite |
| Page templates | HTML (Jinja) |
| Automated tests | pytest |
| Tests on every push | GitHub Actions |
| Backlog and sprints | Jira |

---

## 2. Scrum: the words you must know

| Term | Meaning in our project |
|---|---|
| **Product Backlog** | The full ordered list of everything the product needs: 14 epics, 69 user stories, 10 future items. File: `docs/02_Product_Backlog.md`; also in Jira. |
| **Epic** | A big feature that is split into stories, e.g. *E1 Classroom and laboratory management*. |
| **User story** | One small feature written from a user's view: *"As a lecturer, I want to book a room, so that…"*. Each has **acceptance criteria**, **story points** and **tasks**. |
| **Story points** | A relative size estimate (1, 2, 3, 5, 8, 13), done with Planning Poker. Total: 263 points. |
| **Sprint** | A 2-week time-box with a **Sprint Goal**. We had Sprint 0 to Sprint 5. |
| **Sprint Planning** | Day 1: pick stories from the backlog up to our capacity and agree the goal. |
| **Daily Scrum** | 15 minutes a day: what I did, what I'll do, blockers. |
| **Sprint Review** | Last day: demo the increment to stakeholders. **This is where new requests (change requests) came from.** |
| **Retrospective** | After the review: what went well, what to improve, one action for next sprint. |
| **Velocity** | Points finished per sprint, about 44 on average. |
| **Definition of Ready (DoR)** | A story can enter a sprint only when it is clear, estimated and has acceptance criteria. |
| **Definition of Done (DoD)** | A story is done only when coded, tested, reviewed, merged and passing CI. |
| **Increment** | The working software at the end of a sprint. |
| **Roles** | **Product Owner**: AbdulRahman (owns the backlog and priorities, with Ahmed helping on backlog writing and Jira). **Scrum Master**: Galal (runs the events, removes blockers, keeps Jira clean). **Developers**: all three. |

**Sprint by sprint:**

| Sprint | Delivered |
|---|---|
| 0 | Foundation: login and roles, database migrations, the EAV engine |
| 1 | Facilities module |
| 2 | Curriculum module |
| 3 | Staff module |
| 4 | Community module |
| 5 | Change requests from all the reviews, admin tools, REST API, hardening |

---

## 3. The four modules: what each feature does and where it is

Run `python run.py`, open http://localhost:5000, and log in. Every password is `password`.

### 3.1 Facilities (owner: Galal)

| Feature from the brief | What we built | Log in as | Open |
|---|---|---|---|
| **Classroom & lab management** | Room list, searching for free rooms by time and capacity, booking once or weekly, approval of bookings, maintenance reports, **usage report** | `facilities` | Facilities → Rooms & labs / Bookings / Maintenance / Usage report |
| **Administrative office automation** | Student records, public online admission form → registrar accepts → student account created automatically, transcripts with GPA, transcript requests | `registrar` | Facilities → Student records / Admissions |
| **Resource allocation** | Equipment and software licences allocated to departments, staff or students, with stock control (you can't allocate more than you have) | `facilities` | Facilities → Resources |

**The demo moment:** book a room, then try to book the same room at an overlapping time. The system refuses with *"BR-12: room is already booked"*. The **database** enforces this, not just the web page.

### 3.2 Curriculum (owner: Ahmed)

| Feature | What we built | Log in as | Open |
|---|---|---|---|
| **Core & elective subjects** | Course catalogue; each programme has core and elective courses; students see their core courses and choose electives (prerequisites and capacity checked) | `student.sara` | Curriculum → My program |
| **Technology (LMS) integration** | Each course section links to an LMS (Moodle/Canvas…), with sync, a JSON export feed, and multimedia content (videos, documents, links) by week | `prof.smith` | Curriculum → a section page |
| **Assessment & evaluation** | Professors create assignments, quizzes (auto-graded) and exams, then grade and give feedback; grades are visible **only** to that student, and only after release; total weights can't exceed 100% | `prof.smith`, then `student.sara` | Assessment page → grade; student: Curriculum → Grades |

### 3.3 Staff (owner: AbdulRahman)

| Feature | What we built | Log in as | Open |
|---|---|---|---|
| **Professor & TA management** | Staff directory (contact, office hours, courses); TAs see and manage their duties | any user | Staff → Directory; `ta.omar` → TA duties |
| **Performance tracking** | Performance reviews (score calculated automatically), research publications (public or private), professional development | `hr.hana` | Staff → Performance / Research / Development |
| **Payroll & HR integration** | Payslips, CSV import from the HR system, leave requests with balance checks, benefits | `hr.hana`, `prof.smith` | Staff → Payroll / Leave / Benefits |

### 3.4 Community (owners: Ahmed for parent-to-teacher, AbdulRahman for student-to-staff, Galal for announcements & events)

| Feature | What we built | Log in as | Open |
|---|---|---|---|
| **Parent-to-teacher** | Parent portal showing the child's courses, grade progress and transcript, plus messaging the child's teachers and announcements for parents | `parent.ahmed` | Community → Parent portal |
| **Student-to-staff** | Private messages, meeting requests with professors (time, in person or online; the professor confirms or declines), and a Q&A forum for academic guidance | `student.sara` | Community → Messages / Meetings / Forum |
| **Announcements & events** | Announcements targeted by role, department or course; an events calendar with RSVP; important deadlines | `registrar` | Community → Announcements / Events |

---

## 4. The EAV model (5 marks, the most important part)

### The problem
A normal table has fixed columns. When the Facilities office later says *"we also need to know whether each room has a smart board"*, you would normally:
1. change the table (`ALTER TABLE room ADD has_smart_board`);
2. change the code;
3. change the forms;
4. test and redeploy.

Every new request means a database change.

### The solution: Entity–Attribute–Value
Instead of a column, we store the extra information as **rows**:

| Entity (which thing) | Attribute (which property) | Value |
|---|---|---|
| Room M-101 | has_smart_board | yes |
| Room M-101 | wheelchair_accessible | yes |
| Room S-LAB1 | computer_count | 30 |

A new property is just a **new row in the attribute table**. No table changes. An administrator can add it from a screen, the **EAV designer**, and it appears automatically on that object's form, its list, its filters and the API.

### Our design: "hybrid" EAV with typed values
- **Hybrid:** fixed, well-known fields (room code, capacity) stay as normal columns. Only *extra or changing* fields go in EAV. This keeps the database fast and simple where nothing changes.
- **8 objects are EAV-enabled:** room, resource, student, admission, course, assessment, staff and event.
- **Pure EAV:** completely new kinds of objects can be created with no table at all. Our examples are **Student clubs** and **Lab safety inspections**, both requested in Sprint 4.
- **Typed value tables:** values aren't all stored as text. There are 5 tables: text, long text, integer, decimal and date. A number is stored as a real number and can be compared and sorted correctly.
- **8 EAV integrity rules (EAV-01..08)**, enforced by database triggers, fix EAV's usual weakness of having no validation:
  - the value is stored in the right type table;
  - required fields;
  - minimum/maximum for numbers;
  - regex patterns (e.g. ORCID iD format);
  - unique values (e.g. a licence key can't repeat);
  - select options must belong to their attribute;
  - one value per entity and attribute;
  - automatic cleanup when an object is deleted.
- **History:** every change to an EAV value is logged with its old value.
- **One view (`v_eav_value`)** shows all values from all 5 tables together, for reporting.

**Where it is:**

| Part | Location |
|---|---|
| Tables | `database/migrations/002_eav.sql` |
| Logic | `app/eav.py` |
| Explanation | `docs/06_EAV_Model.md` |
| Screen | Custom data → EAV designer |

**EAV trade-offs (they may ask):**
- Queries are more complex and slower than plain columns. That's why we use it *only* for the changing parts (hybrid).
- Validation is harder. That's why we added typed tables and the 8 trigger rules.

---

## 5. Change anticipation (3 + 3 marks)

The brief asks for change anticipation in **two places**.

### 5.1 In the backlog
- Every user story has two extra fields:
  - **"Anticipated change":** what will probably change later;
  - **"Design response":** how our design already absorbs it.
- We kept about **15% of each sprint's capacity** free for change requests.
- **12 change requests (CR-01..CR-12)** arrived at Sprint Reviews from stakeholders. Each one went through the same process: raise → impact analysis → Product Owner decides → into the backlog.

| Outcome | CRs | Example |
|---|---|---|
| Done with **zero schema change** (EAV / lookup data only) | 9 | CR-01: smart board, wheelchair access, computer count on rooms |
| Already covered by the original design | 2 | CR-10: online/hybrid courses |
| Deferred to the future list | 1 | CR-12: online fee payment |

- **10 future items (icebox)**, each with a note on why the design is already ready for it.
- File: `docs/04_Change_Anticipation.md` (the change log is in the middle).

### 5.2 In the database architecture
- **EAV** for new fields and new object types (section 4).
- **Lookup table** for every list of values: room types, booking purposes, leave types and so on. Adding *"Recording studio"* (CR-09) is one row, not a code change.
- **Versioned migrations:**
  - 7 numbered SQL files, applied in order;
  - an applied file is never edited; a change is always a new file;
  - migration **007** delivered 9 change requests with **only INSERTs and zero ALTER TABLE**. This is our proof.
- **42 business rules (BR-01..BR-66) enforced inside the database**, so any future screen, API or import must also obey them:

| Mechanism | Example rule |
|---|---|
| CHECK | a booking must end after it starts (BR-11) |
| UNIQUE | usernames and emails can't repeat |
| Foreign keys | a booking must belong to a real room |
| Triggers | no double booking (BR-12); section capacity; prerequisites; leave balance |
| Generated columns | net pay = gross + allowances − deductions |

- **Normalised to BCNF:** every fact is stored once.
- File: `docs/05_Database_Architecture.md`, with ER diagrams and the full rules table (rule → how it's enforced → which test proves it).

---

## 6. Jira (3 marks)

- **Board:** https://chessaccountako1.atlassian.net/jira/software/projects/SCRUM/boards/1
- **Contents:**
  - 6 sprints (UMS Sprint 0–5);
  - 14 epics;
  - 79 stories, each with story points, its epic as parent and an owner;
  - 267 sub-tasks.
- **Status:** Sprints 0–4 are completed; Sprint 5 is active.
- **Assignment:** stories are assigned by module to AbdulRahman, Galal and Ahmed. The shared change-request epic is unassigned.
- **How it got there:** the backlog lives in one file (`scrum/backlog.py`). A script generated the docs and the Jira import, and `jira/push_to_jira.py` created everything through the Jira API, so the docs and Jira always match.

**What to click:** **Backlog** (epics panel on the left; completed sprints are under *Completed sprints*) → **Board** (Sprint 5) → **Reports**, if your project shows it → open one story to show its description, acceptance criteria, points, parent epic, sub-tasks and assignee.

---

## 7. Git (2 marks) and teamwork (3 marks)

- **Repo:** https://github.com/chessenjoyer1000101/agile
- **Workflow:**
  - `main` holds the finished code;
  - each piece of work happens in a branch named after its Jira key, merged through a pull request with a review;
  - the PR template includes the Definition of Done checklist.
- **CI:** GitHub Actions runs all 64 tests on every push (**Actions** tab, green ticks).
- **Teamwork evidence:** `docs/08_Teamwork.md`, with:
  - roles;
  - Scrum events and times;
  - the working agreement;
  - the Git rules;
  - a RACI table (who is responsible for what);
  - a contribution log.

  Plus the Jira assignments, and **each member's own commits and pull requests**.

---

## 8. Tests (part of "complete implementation")

There are 64 automated tests (`python -m pytest -q`):

| File | What it tests |
|---|---|
| `tests/test_rules.py` | each business rule: try to break it and expect the database to refuse |
| `tests/test_eav.py` | each EAV rule, plus history, search and pure-EAV objects |
| `tests/test_workflows.py` | one end-to-end test per user story, e.g. book → clash refused → approve |
| `tests/test_smoke.py` | logs in as each of the 11 demo users and opens every page: no errors and no forbidden access |

---

## 9. What to open for the instructor

### Before the discussion (10 minutes before)
1. Run the app on one laptop:
   ```
   cd agile
   pip install -r requirements.txt
   python run.py
   ```
   For a clean demo, delete `instance/ums.sqlite3` first to reset the demo data.
2. Open these **browser tabs** in this order:
   1. http://localhost:5000 (the app; log in as `admin`)
   2. https://github.com/chessenjoyer1000101/agile (the repo)
   3. The GitHub **Actions** tab (green CI)
   4. The Jira **Backlog**: https://chessaccountako1.atlassian.net/jira/software/projects/SCRUM/boards/1/backlog
   5. The Jira **Board**
   6. `docs/04_Change_Anticipation.md` on GitHub (the CR log)
   7. `docs/05_Database_Architecture.md` on GitHub (ER diagrams and rules)
3. Keep `submission/UMS_Project_Report.pdf` open as a backup.

### The demo, in the order of the marks (about 12 minutes)

| # | Show | Who presents | Say |
|---|---|---|---|
| 1 | Repo front page and README criteria table | AbdulRahman | "Here is how each criterion maps to evidence." |
| 2 | Commit history, a pull request, the Actions tab | Galal | "Branches, reviews, CI on every push." |
| 3 | Jira backlog → open a story → board → reports | Galal (Scrum Master) | "All 360 items, 6 sprints, points, owners." |
| 4 | `docs/02` and `docs/03` on GitHub (one story; one sprint plan with review and retro) | AbdulRahman (Product Owner) | "Every story has acceptance criteria and an anticipated change." |
| 5 | **Facilities**: as `facilities`, book M-101 → try an overlapping booking → refused (BR-12) → Usage report | Galal | |
| 6 | **Curriculum**: as `prof.smith`, open the CS305 section (LMS, content, assessments) → grade; as `student.sara`, My program → electives → Grades | Ahmed | |
| 7 | **Staff**: as `hr.hana`, Directory → Payroll (CSV import) → Leave approval | AbdulRahman | |
| 8 | **Community**: as `parent.ahmed`, Parent portal → message teacher (Ahmed); as `student.sara`, Forum / Meetings (AbdulRahman); Events (Galal) | Ahmed, AbdulRahman, Galal | |
| 9 | **EAV live demo**: as `admin`, Custom data → EAV designer → Room / Laboratory → add attribute `projector_type` (select: LCD, Laser) → open a room → Edit → the new field is there → save → the rooms list can filter by it | Ahmed | "No ALTER TABLE, no code change. This is change anticipation in the database." |
| 10 | Custom data → Student clubs | Ahmed | "A whole new object type with no table (pure EAV)." |
| 11 | Change-request log and migration `007_change_requests.sql` | Galal | "9 of 12 CRs done with INSERTs only." |
| 12 | Terminal: `python -m pytest -q` → 64 passed | AbdulRahman | |

---

## 10. Likely questions and good answers

**Why Scrum?** Requirements weren't fully known at the start and stakeholders kept giving feedback. Short sprints let us deliver working modules early and adjust after each review.

**How did you estimate?** Planning Poker with story points (Fibonacci). Capacity per sprint came from our velocity, minus about 15% buffer for change requests.

**What is the difference between DoR and DoD?** DoR is the entry condition into a sprint (the story is clear and estimated). DoD is the exit condition (coded, tested, reviewed, merged, CI green).

**What is EAV, and why not just add columns?** Entity-Attribute-Value stores properties as rows (entity, attribute, value). New fields need no schema change, so stakeholders' new requests are handled by data, not redesign. We used it **hybrid**: stable fields stay as columns for speed and simplicity, and only volatile fields use EAV.

**What are EAV's disadvantages, and how did you handle them?**

| Disadvantage | How we handled it |
|---|---|
| Weak typing | 5 typed value tables |
| No validation | 8 trigger rules: required, range, regex, unique, options |
| Complex queries | a unified view plus a search service; EAV only where needed |
| Lost history | a value history table |

**Why put rules in the database instead of only the code?** The database is the last line of defence. Any new screen, API, import script or future system must obey the rules too. Example: double booking is impossible even if someone writes a buggy page.

**What is a trigger?** Code the database runs automatically before or after an insert/update. For example, before inserting a booking it checks for overlaps and aborts with BR-12.

**What is normalisation / BCNF?** Organising tables so every fact is stored once and every column depends only on the key. This avoids update anomalies.

**What happens when a new requirement arrives?** It's logged as a CR. We analyse its impact (can it be done with EAV or a lookup?). The PO decides and it enters the backlog. Most were data-only, done in minutes from the admin screens.

**How do you know the system works?** 64 automated tests: one per rule, one per story and a crawl of every page for every role. CI runs them on every push.

**Why SQLite?** Zero setup for a course project, and it supports foreign keys, CHECK constraints, triggers and generated columns. The SQL is standard, so it could move to PostgreSQL.

**How was the work divided?** By module. AbdulRahman: platform, Staff and student-to-staff communication (also Product Owner). Galal: Facilities and announcements & events (also Scrum Master). Ahmed: the EAV model, Curriculum, parent-to-teacher communication, UI and tests. Change requests were shared. See the Jira assignees, `docs/08_Teamwork.md` and each member's pull requests.
