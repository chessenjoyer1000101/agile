import csv
import json
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backlog as B  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIORITY = {"Must": "High", "Should": "Medium", "Could": "Low"}
EPIC = {e["id"]: e for e in B.EPICS}
SPRINT = {s["id"]: s for s in B.SPRINTS}


def default_tasks(story):
    if story.get("tasks"):
        return story["tasks"]
    if story.get("cr"):
        return [f"Data-only migration for {story['cr']} (no DDL)", "Verify attributes on forms, lists and filters", "Automated test"]
    return ["DB: tables, constraints/triggers and migration", "Backend: routes and service logic",
            "UI: templates and forms", "Tests: automated tests for acceptance criteria and rules"]


def story_text(s):
    lines = [f"As a {s['as_a']}, I want {s['i_want']}, so that {s['so_that']}.", "", "Acceptance criteria:"]
    lines += [f"- {a}" for a in s["ac"]]
    lines += ["", "Change anticipation:", f"- Anticipated change: {s['change']}", f"- Design response: {s['strategy']}"]
    if s.get("cr"):
        lines.append(f"- Origin: change request {s['cr']} (see docs/04_Change_Anticipation.md)")
    lines += ["", f"Implementation: {s['impl']}", f"Backlog id: {s['id']}"]
    return "\n".join(lines)


def working_days(start, n=10):
    d = date.fromisoformat(start)
    days = []
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    return days


def product_backlog_md():
    total = sum(s["points"] for s in B.STORIES)
    out = [f"# Product Backlog - {B.PROJECT}", "",
           "> Generated from `scrum/backlog.py` by `python scrum/generate.py` - edit the data file, not this document.", "",
           f"**{len(B.EPICS)} epics · {len(B.STORIES)} user stories · {total} story points · {len(B.SPRINTS)} sprints** "
           f"(+ {len(B.FUTURE)} anticipated future items in the icebox).", "",
           "Priorities use MoSCoW (Must / Should / Could) and map to Jira priorities High / Medium / Low. "
           "Estimates are story points (Fibonacci) from Planning Poker.", "",
           "## Definition of Ready", ""] + [f"- {x}" for x in B.DEFINITION_OF_READY] + ["", "## Definition of Done", ""] + \
          [f"- {x}" for x in B.DEFINITION_OF_DONE] + ["", "## Overview by epic", "",
                                                      "| Epic | Module | Title | Stories | Points | Sprint(s) |", "|---|---|---|---|---|---|"]
    for e in B.EPICS:
        st = [s for s in B.STORIES if s["epic"] == e["id"]]
        sprints = sorted({s["sprint"] for s in st})
        out.append(f"| {e['id']} | {e['module']} | {e['title']} | {len(st)} | {sum(s['points'] for s in st)} | "
                   f"{', '.join(str(x) for x in sprints)} |")
    out += ["", "## Overview of all stories", "", "| ID | Story | Epic | Sprint | Pts | Priority | Status |", "|---|---|---|---|---|---|---|"]
    for s in B.STORIES:
        out.append(f"| {s['id']} | {s['title']}{' (' + s['cr'] + ')' if s.get('cr') else ''} | {s['epic']} | {s['sprint']} | {s['points']} | {s['priority']} | {B.status(s)} |")

    for module in ["Platform", "Facilities", "Curriculum", "Staff", "Community"]:
        out += ["", f"## {module} module" if module != "Platform" else "## Platform (cross-cutting)", ""]
        for e in [e for e in B.EPICS if e["module"] == module]:
            out += [f"### {e['id']} - {e['title']}", "", f"_{e['desc']}_", ""]
            for s in [s for s in B.STORIES if s["epic"] == e["id"]]:
                out += [f"#### {s['id']} · {s['title']}", "",
                        f"**Sprint** {s['sprint']} · **Points** {s['points']} · **Priority** {s['priority']}"
                        + (f" · **Origin** {s['cr']}" if s.get("cr") else ""), "",
                        f"> As a **{s['as_a']}**, I want **{s['i_want']}**, so that **{s['so_that']}**.", "",
                        "**Acceptance criteria**", ""] + [f"- [x] {a}" for a in s["ac"]] + [
                        "", "**Change anticipation**", "",
                        f"- *Anticipated change:* {s['change']}", f"- *Design response:* {s['strategy']}", "",
                        f"**Tasks:** {'; '.join(default_tasks(s))}", "", f"**Implemented in:** `{s['impl']}`", ""]
    out += ["", "## Icebox - anticipated future items", "",
            "Known-unknowns kept visible so that today's design does not block them (see 04_Change_Anticipation.md).", "",
            "| ID | Item | Epic | Rough size | Why the current design is ready |", "|---|---|---|---|---|"]
    for f in B.FUTURE:
        out.append(f"| {f[0]} | {f[1]} | {f[2]} | {f[3]} | {f[4]} |")
    return "\n".join(out) + "\n"


def sprint_plans_md():
    out = [f"# Sprint Plans, Reviews and Retrospectives - {B.PROJECT}", "",
           "> Generated from `scrum/backlog.py`. Sprints are 2 weeks (10 working days). Events: Sprint Planning (day 1), "
           "Daily Scrum (15 min), Backlog Refinement (Wednesday), Sprint Review and Retrospective (day 10).", "",
           "## Scrum team", "", "| Role | Member | Responsibilities |", "|---|---|---|"]
    out += [f"| {r} | {n} | {d} |" for r, n, d in B.TEAM]
    out += ["", "## Release plan", "", "| Sprint | Dates | Goal (short) | Committed pts | Velocity |", "|---|---|---|---|---|"]
    for sp in B.SPRINTS:
        pts = sum(s["points"] for s in B.STORIES if s["sprint"] == sp["id"])
        done = sum(s["points"] for s in B.STORIES if s["sprint"] == sp["id"] and B.status(s) == "Done")
        velocity = f"{done} so far" if sp.get("in_progress") else done
        out.append(f"| {sp['id']} | {sp['start']} -> {sp['end']} | {sp['goal'].split(':')[0]} | {pts} | {velocity} |")
    closed = [sp for sp in B.SPRINTS if not sp.get("in_progress")]
    total = sum(s["points"] for s in B.STORIES if s["sprint"] in {sp["id"] for sp in closed})
    out += ["", f"Delivered in the {len(closed)} finished sprints: **{total} points** - average velocity "
            f"**{total / len(closed):.1f} points/sprint**. Sprint 5 is the current sprint.", ""]
    for sp in B.SPRINTS:
        stories = [s for s in B.STORIES if s["sprint"] == sp["id"]]
        pts = sum(s["points"] for s in stories)
        out += [f"## {sp['name']} ({sp['start']} -> {sp['end']})", "", f"**Sprint goal:** {sp['goal']}", "",
                f"**Capacity:** {sp['capacity']} pts (incl. ~15% buffer for change requests and bugs) · **Committed:** {pts} pts", "",
                "### Sprint backlog", "", "| ID | Story | Pts | Owner | Tasks | Status |", "|---|---|---|---|---|---|"]
        for s in stories:
            out.append(f"| {s['id']} | {s['title']} | {s['points']} | {B.owner(s)} | {len(default_tasks(s))} | {B.status(s)} |")
        days = working_days(sp["start"])
        out += ["", "### Burndown (ideal remaining story points per day)", "", "| Day | " + " | ".join(d.strftime("%d %b") for d in days) + " |",
                "|---" * (len(days) + 1) + "|",
                "| Ideal | " + " | ".join(f"{pts - pts * (i + 1) / len(days):.0f}" for i in range(len(days))) + " |", "",
                "_The actual burndown is in the Jira sprint report (Reports -> Burndown chart)._", "",
                "### Sprint Review", "", sp["review"], "", "### Retrospective", ""]
        if sp["retro"]:
            out += [f"- **Went well:** {sp['retro']['well']}", f"- **To improve:** {sp['retro']['improve']}",
                    f"- **Action item:** {sp['retro']['action']}", ""]
        else:
            out += [f"_Planned for {sp['end']}, after the Sprint Review._", ""]
    return "\n".join(out) + "\n"


def jira_rows():
    rows = []
    for e in B.EPICS:
        st = [s for s in B.STORIES if s["epic"] == e["id"]]
        rows.append({"Issue Id": e["id"], "Parent Id": "", "Issue Type": "Epic", "Summary": f"[{e['module']}] {e['title']}",
                     "Epic Name": e["title"], "Description": e["desc"] + "\n\nStories: " + ", ".join(s["id"] for s in st),
                     "Priority": "High", "Story Points": "", "Sprint": "", "Component": e["module"],
                     "Labels": [e["module"].lower(), "epic"]})
    for s in B.STORIES:
        labels = [EPIC[s["epic"]]["module"].lower(), f"sprint-{s['sprint']}", s["id"].lower(),
                  "owner-" + B.owner(s).lower().replace(" ", "-")]
        if s.get("cr"):
            labels += ["change-request", s["cr"].lower()]
        rows.append({"Issue Id": s["id"], "Parent Id": s["epic"], "Issue Type": "Story", "Summary": f"{s['id']} {s['title']}",
                     "Epic Name": "", "Description": story_text(s) + f"\n\nOwner: {B.owner(s)}", "Owner": B.owner(s), "Priority": PRIORITY[s["priority"]],
                     "Story Points": str(s["points"]), "Sprint": SPRINT[s["sprint"]]["name"], "Component": EPIC[s["epic"]]["module"],
                     "Labels": labels})
        for i, t in enumerate(default_tasks(s), start=1):
            rows.append({"Issue Id": f"{s['id']}-T{i}", "Parent Id": s["id"], "Issue Type": "Sub-task", "Summary": t, "Owner": B.owner(s),
                         "Epic Name": "", "Description": f"Sub-task of {s['id']} {s['title']}", "Priority": PRIORITY[s["priority"]],
                         "Story Points": "", "Sprint": SPRINT[s["sprint"]]["name"], "Component": EPIC[s["epic"]]["module"],
                         "Labels": [s["id"].lower()]})
    for f in B.FUTURE:
        rows.append({"Issue Id": f[0], "Parent Id": f[2], "Issue Type": "Story", "Summary": f"{f[0]} {f[1]}", "Epic Name": "",
                     "Description": f"Anticipated future requirement (icebox).\n\nWhy the current design is ready: {f[4]}",
                     "Priority": "Low", "Story Points": str(f[3]), "Sprint": "", "Component": EPIC[f[2]]["module"],
                     "Labels": ["icebox", "change-anticipation"]})
    return rows


def write_csv(rows, path):
    max_labels = max(len(r["Labels"]) for r in rows)
    header = ["Issue Id", "Parent Id", "Issue Type", "Summary", "Epic Name", "Description", "Priority", "Story Points", "Sprint", "Component"] + ["Labels"] * max_labels
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        for r in rows:
            w.writerow([r[h] for h in header[:10]] + r["Labels"] + [""] * (max_labels - len(r["Labels"])))


def main():
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "jira"), exist_ok=True)
    with open(os.path.join(ROOT, "docs", "02_Product_Backlog.md"), "w", encoding="utf-8") as fh:
        fh.write(product_backlog_md())
    with open(os.path.join(ROOT, "docs", "03_Sprint_Plans.md"), "w", encoding="utf-8") as fh:
        fh.write(sprint_plans_md())
    rows = jira_rows()
    write_csv(rows, os.path.join(ROOT, "jira", "jira_import.csv"))
    with open(os.path.join(ROOT, "jira", "backlog.json"), "w", encoding="utf-8") as fh:
        json.dump({"project_key": B.JIRA_KEY, "sprints": B.SPRINTS, "issues": rows}, fh, indent=1)
    counts = {}
    for r in rows:
        counts[r["Issue Type"]] = counts.get(r["Issue Type"], 0) + 1
    print("Generated docs/02_Product_Backlog.md, docs/03_Sprint_Plans.md, jira/jira_import.csv, jira/backlog.json")
    print("Jira issues:", counts, "total", len(rows))
    for sp in B.SPRINTS:
        pts = sum(s["points"] for s in B.STORIES if s["sprint"] == sp["id"])
        flag = "" if pts <= sp["capacity"] else "  <-- over capacity!"
        print(f"  Sprint {sp['id']}: {pts} pts committed / capacity {sp['capacity']}{flag}")


if __name__ == "__main__":
    main()
