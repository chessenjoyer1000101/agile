# Change Anticipation in the Product Backlog

Scrum assumes requirements **will** change. This document shows how the UMS backlog was built to expect change and to absorb it cheaply:
- every backlog item records its anticipated change,
- known-unknowns are kept visible in the backlog,
- capacity is reserved for change,
- incoming change requests follow a clear process, which is evidenced by a change log.

The database side of change anticipation is described in [05_Database_Architecture.md §6](05_Database_Architecture.md#6-change-anticipation-in-the-database).

---

## 1. Practices used

| Practice | How it shows in our backlog |
|---|---|
| **Change field on every story** | Each of the 69 stories in [02_Product_Backlog.md](02_Product_Backlog.md) has *Anticipated change* and *Design response*. Both are also copied into the Jira description. Refinement does not mark a story Ready without them (Definition of Ready). |
| **Volatility rating per epic** | §2 below. Highly volatile epics get flexible designs (EAV, lookups) and smaller stories. |
| **Change buffer in every sprint** | Capacity is planned ~15% above commitment (e.g. Sprint 1: 58 committed / 66 capacity) to absorb change requests and bugs without breaking the sprint goal. |
| **Last responsible moment** | Details of volatile features (e.g. which admission fields Medicine needs) are not built until a stakeholder asks. The *ability* to add them (EAV) is built in Sprint 0. |
| **Icebox of known-unknowns** | 10 anticipated future items (FB-01…FB-10) are in the backlog and in Jira (label `icebox`). Each records why today's design will not block it. |
| **Sprint Review as change intake** | Every review ends by asking stakeholders: "what would you change?" Answers become change requests (CR-xx) with impact analysis. |
| **Continuous refinement** | Weekly refinement re-orders the backlog. Items keep a backlog id (US-xx), so history stays traceable even when they are re-prioritised. |
| **Small, vertical stories** | Stories are ≤ 8 points and vertical (DB + backend + UI + tests), so each can be re-planned on its own. |
| **Automated tests as a change safety-net** | 49 tests, one per rule and story, run in CI. A change that breaks an earlier story is caught immediately. |

## 2. Volatility assessment

| Epic | Volatility | Expected changes | Design decision taken in advance |
|---|---|---|---|
| E0 Platform | Medium | SSO, new roles, new notification channels | Roles as data; auth isolated; notification outbox |
| E1 Rooms & labs | **High** | New room features, room types, booking purposes, recurrence rules | Room = hybrid EAV; types/purposes in `lookup`; recurrence group |
| E2 Admin office | **High** | Faculty-specific admission data, new student fields every year, payment | Student & admission = hybrid EAV; decision logic isolated |
| E3 Resources | Medium | New resource kinds, licence data, new allocation targets | Resource = hybrid EAV; `target_type` extendable |
| E4 Subjects | Medium | Program restructuring, prerequisite rules, accreditation data | core/elective on `program_course`; course = hybrid EAV |
| E5 LMS | **High** | Other LMS vendors, LTI, new content types | Provider value + stable JSON feed; content type list |
| E6 Assessment | Medium | Grading-scale reform, new question types, rubrics | `grade_scale` table; question/option model; assessment = EAV |
| E7 Staff directory | Low | Extra profile fields | Staff = hybrid EAV |
| E8 Performance | Medium | New review dimensions, research integrations | Scores 1–5 + EAV for new dimensions; DOI stored |
| E9 Payroll/HR | **High** | HR system API, leave policy, tax rules | Payroll computed by HR and imported; `leave_type` policy table |
| E10 Parent portal | Medium | Guardians who are not parents, attendance | M:N `guardian_link` with relationship |
| E11 Student-staff | Low | Group chats, calendar sync | N-participant conversations |
| E12 Announcements | Medium | New audiences, push channels | Nullable audience columns = wildcard; urgent → notifications |

## 3. Change management process

```
Stakeholder / Review feedback
        │
        ▼
 1. Capture as CR-xx in Jira (label change-request), original wording kept
        │
        ▼
 2. Impact analysis by the Developers (≤ 15 min in refinement):
      - which stories/epics are affected?   - schema change or data-only (EAV/lookup)?
      - rules/tests affected?               - estimate in story points
        │
        ▼
 3. Product Owner decides: accept → order in Product Backlog | defer → icebox | reject (reason recorded)
        │
        ▼
 4. Accepted CR becomes a user story (US-xx, field "Origin: CR-xx") with ACs and change anticipation
        │
        ▼
 5. Planned in a coming sprint (or pulled into the current one from the 15% buffer if it does not endanger the sprint goal)
        │
        ▼
 6. Delivered, demonstrated in review, CR closed; change log updated (§4)
```

Rules:
- **The sprint goal is protected.** A CR can enter a running sprint only through the buffer and only if the PO and Developers agree.
- A CR that needs **DDL** gets a new numbered migration. Applied migrations are never edited.
- A CR that is **data-only** (EAV attribute, lookup value) can be done by an administrator directly. It is still recorded in the backlog for traceability, and for reproducibility it is also captured as a data migration (see `007_change_requests.sql`).

## 4. Change request log

| CR | Raised in | By (stakeholder) | Request | Impact analysis | Decision | Delivered by | Cost | Schema change? |
|---|---|---|---|---|---|---|---|---|
| CR-01 | Sprint 0 review | Facilities | Know which rooms have smart boards, wheelchair access, number of computers | Room is hybrid EAV → 3 attributes; filter already generic | Accept, Sprint 5 | US-58 | 2 pts | **No** |
| CR-02 | Sprint 1 review | IT department | Licence key (unique), licence expiry, asset tag on resources | Resource hybrid EAV; uniqueness via EAV-06 | Accept | US-59 | 2 pts | **No** |
| CR-03 | Sprint 1 review | Faculty of Medicine | Entrance-exam score (0–100) and interview date on applications | Admission hybrid EAV; range via EAV-05; public form renders EAV | Accept | US-60 | 2 pts | **No** |
| CR-04 | Sprint 2 review | Accreditation office | Teaching language and accreditation code per course | Course hybrid EAV; select options | Accept | US-61 | 2 pts | **No** |
| CR-05 | Sprint 3 review | HR | ORCID iD (validated) and LinkedIn on staff | Staff hybrid EAV; regex validation | Accept (done by admin in 10 min, then recorded) | US-62 | 1 pt | **No** |
| CR-06 | Sprint 3 review | Registrar | Emergency contact and scholarship flag on students | Student hybrid EAV | Accept | US-63 | 1 pt | **No** |
| CR-07 | Sprint 4 review | Events office | Online meeting link on events | Event hybrid EAV (url) | Accept | US-64 | 1 pt | **No** |
| CR-08 | Sprint 4 review | Student Affairs, Lab Safety | Register student clubs; record lab safety inspections | New business objects → pure-EAV entity types with generic screens | Accept | US-65 | 3 pts | **No** |
| CR-09 | Sprint 4 review | Media department | Room type "Recording Studio", resource type "Vehicle" | Lookup values | Accept | US-66 | 1 pt | **No** |
| CR-10 | Sprint 2 planning | Students' union | Online & hybrid course delivery | Was anticipated in Sprint 0 design (`delivery_mode`, LMS epic) | Already covered | US-27, US-29 | 0 | No |
| CR-11 | Sprint 3 review | Parents' committee | Parents with several children / two guardians per child | Was anticipated (`guardian_link` M:N) | Already covered | US-49 | 0 | No |
| CR-12 | Sprint 4 review | Finance | Online fee payment | Large; needs payment provider | **Deferred** to icebox (FB-04) | — | 13 pts (est.) | Yes (future) |

**Outcome.** Twelve change requests arrived. Eleven were absorbed with **zero schema changes** at a total cost of 13 story points, about 5% of the delivered scope. One large request was consciously deferred. Without the anticipation built into the design, CR-01 to CR-09 alone would have needed nine schema migrations and code/UI changes in every module.

## 5. Backlog evolution (re-ordering because of change)

| When | Change to the backlog | Reason |
|---|---|---|
| Sprint 0 refinement | US-05 "EAV" (13 pts) split into US-05/06/07 | Retro action: stories > 8 pts are split |
| Sprint 1 planning | US-14 (approval workflow) moved from Must to Should | PO: auto-approval of class bookings covers most cases |
| Sprint 2 review | US-31 (LMS feed) added | Stakeholders want LMS sync before quizzes are used in Moodle |
| Sprint 3 refinement | BR-58 leave-balance bug found → test added to DoD | Retro action Sprint 3 |
| Sprint 4 review | CR-08 accepted → US-65 added to Sprint 5 | New registers requested |
| Sprint 5 planning | CR-12 moved to icebox FB-04 | Outside release scope |

## 6. Icebox (anticipated future requirements)

| ID | Item | Why the current design does not block it |
|---|---|---|
| FB-01 | Single sign-on | Authentication isolated in `app/auth.py`; users keyed by username/e-mail |
| FB-02 | Native mobile app | REST API (`/api/...`) already exposes the core data |
| FB-03 | E-mail/SMS/push notifications | `notification` acts as an outbox |
| FB-04 | Online fee payment | Requests can reference a future payment table |
| FB-05 | Attendance tracking | Section, booking and enrolment link students to sessions |
| FB-06 | Timetable generation | Rooms, capacities, sections and bookings are normalised inputs |
| FB-07 | Multi-language UI | Course language already captured; UI strings in templates |
| FB-08 | Multi-campus | `building` can gain `campus_id` through one migration |
| FB-09 | Waiting lists | `enrollment.status` can gain `waitlisted` |
| FB-10 | File uploads | Content and submission columns can point to file storage |
