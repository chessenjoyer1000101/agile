# Putting the Backlog into Jira

The complete backlog is ready for Jira in two formats, both generated from `scrum/backlog.py`:

| File | Content |
|---|---|
| `jira/jira_import.csv` | 360 issues: **14 epics, 79 stories** (69 sprint stories + 10 icebox items) and **267 sub-tasks**, with summaries, full descriptions (user story, acceptance criteria, change anticipation, implementation), priority, story points, sprint, component and labels. Parent links use `Issue Id`/`Parent Id`. |
| `jira/backlog.json` + `jira/push_to_jira.py` | The same backlog, pushed through the Jira Cloud REST API. Sprints with goals and dates are created and issues placed in them. |

Run `python scrum/generate.py` to regenerate both files after editing the backlog.

## Option A: CSV import (no code)

1. In Jira Cloud create a **Scrum** software project, e.g. *University Management System*, key **UMS**.
2. *(Recommended)* On the board's Backlog, create sprints named exactly `UMS Sprint 0` … `UMS Sprint 5` with their goals and dates (from [03_Sprint_Plans.md](03_Sprint_Plans.md)). If they do not exist, the importer creates them.
3. Go to **⚙ Settings → System → External system import → CSV** (or, in the project, **⋯ → Import issues from CSV**) and upload `jira/jira_import.csv`.
4. Field mapping:

| CSV column | Jira field |
|---|---|
| Issue Id | Issue Id |
| Parent Id | Parent Id (links stories → epics and sub-tasks → stories) |
| Issue Type | Issue Type |
| Summary | Summary |
| Epic Name | Epic Name (company-managed projects only; ignore otherwise) |
| Description | Description |
| Priority | Priority |
| Story Points | Story Points / Story point estimate |
| Sprint | Sprint |
| Component | Component/s (create components *Platform, Facilities, Curriculum, Staff, Community* or let the importer create them) |
| Labels (×5) | Labels |

5. Run the import and check the result: epics E0–E13, each with its stories, each story with its sub-tasks, every story in its sprint, and the icebox items in the backlog with label `icebox`.

## Option B: REST API script

```bash
export JIRA_URL=https://<site>.atlassian.net
export JIRA_EMAIL=<your-atlassian-email>
export JIRA_API_TOKEN=<api token>          # https://id.atlassian.com/manage-profile/security/api-tokens
export JIRA_PROJECT_KEY=SCRUM
python jira/push_to_jira.py --dry-run      # preview
python jira/push_to_jira.py                # create sprints, epics, stories, sub-tasks
```

The script:
- auto-detects the Scrum board and the story-points field
- creates the sprints with goal and dates
- creates the issues with parent links
- adds each issue to its sprint
- labels each issue `ums-<backlog id>`, so re-running it never creates duplicates

The Jira key mapping is saved to `jira/jira_keys.json`.

## Working with Jira during the sprints

- **Workflow:** To Do → In Progress → In Review → Done. "In Review" means a pull request is open.
- **Smart commits:** branch names and commit messages start with the Jira key, e.g. `SCRUM-23 add booking overlap trigger`. Jira shows the commits and PRs in the issue's *Development* panel once the GitHub for Jira app is connected.
- **Change requests** are created as stories with label `change-request` and `cr-xx`, following [04_Change_Anticipation.md](04_Change_Anticipation.md).
- **Reports used in Sprint Reviews:** Burndown chart, Velocity chart, Sprint report, Cumulative flow.
- **Useful filters:**
  - `project = UMS AND labels = change-request`
  - `project = UMS AND labels = icebox`
  - `project = UMS AND sprint in openSprints()`
