"""Create the whole backlog in Jira Cloud through the REST API.

Creates: sprints on the Scrum board, epics, stories (child of their epic),
sub-tasks (child of their story), icebox stories; puts every issue into its
sprint and sets story points. Idempotent: issues are tagged with a label
"ums-<backlog id>" and skipped if they already exist.

Usage
-----
    export JIRA_URL=https://<your-site>.atlassian.net
    export JIRA_EMAIL=<your Atlassian e-mail>
    export JIRA_API_TOKEN=<token from https://id.atlassian.com/manage-profile/security/api-tokens>
    export JIRA_PROJECT_KEY=UMS            # an existing Scrum (software) project
    python jira/push_to_jira.py --dry-run  # show what would be created
    python jira/push_to_jira.py            # create everything

Optional: JIRA_BOARD_ID (auto-detected), JIRA_STORY_POINTS_FIELD (auto-detected,
e.g. customfield_10016), --no-subtasks, --no-sprints.
Only the Python standard library is used.
"""
import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))


class Jira:
    def __init__(self, url, email, token):
        self.url = url.rstrip("/")
        self.auth = "Basic " + base64.b64encode(f"{email}:{token}".encode()).decode()

    def call(self, method, path, body=None, params=None):
        url = self.url + path + ("?" + urllib.parse.urlencode(params) if params else "")
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": self.auth, "Accept": "application/json", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            raise SystemExit(f"Jira {method} {path} failed: {exc.code} {exc.read().decode()[:500]}")


def adf(text):
    """Plain text -> Atlassian Document Format (required by REST API v3)."""
    content = []
    for para in text.split("\n\n"):
        lines = para.split("\n")
        nodes = []
        for i, line in enumerate(lines):
            if line:
                nodes.append({"type": "text", "text": line})
            if i < len(lines) - 1:
                nodes.append({"type": "hardBreak"})
        content.append({"type": "paragraph", "content": nodes or [{"type": "text", "text": " "}]})
    return {"type": "doc", "version": 1, "content": content}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-subtasks", action="store_true")
    ap.add_argument("--no-sprints", action="store_true")
    args = ap.parse_args()

    with open(os.path.join(HERE, "backlog.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    issues = [i for i in data["issues"] if not (args.no_subtasks and i["Issue Type"] == "Sub-task")]

    if args.dry_run:
        for i in issues:
            print(f"{i['Issue Type']:9} {i['Issue Id']:10} parent={i['Parent Id'] or '-':6} sprint={i['Sprint'] or '-':13} {i['Summary']}")
        print(f"\n{len(issues)} issues, {len(data['sprints'])} sprints would be created.")
        return

    env = {k: os.environ.get(k) for k in ("JIRA_URL", "JIRA_EMAIL", "JIRA_API_TOKEN", "JIRA_PROJECT_KEY")}
    missing = [k for k, v in env.items() if not v]
    if missing:
        sys.exit("Missing environment variables: " + ", ".join(missing))
    jira = Jira(env["JIRA_URL"], env["JIRA_EMAIL"], env["JIRA_API_TOKEN"])
    key = env["JIRA_PROJECT_KEY"]

    # issue types available in the project
    meta = jira.call("GET", f"/rest/api/3/issue/createmeta/{key}/issuetypes")
    types = {t["name"]: t["id"] for t in meta.get("issueTypes", meta.get("values", []))}
    subtask_type = next((n for n in types if n.lower() in ("sub-task", "subtask")), None)
    print("Issue types:", ", ".join(types))

    sp_field = os.environ.get("JIRA_STORY_POINTS_FIELD")
    if not sp_field:
        for f in jira.call("GET", "/rest/api/3/field"):
            if f["name"].lower() in ("story points", "story point estimate"):
                sp_field = f["id"]
                break
    print("Story points field:", sp_field)

    board_id = os.environ.get("JIRA_BOARD_ID")
    if not board_id and not args.no_sprints:
        boards = jira.call("GET", "/rest/agile/1.0/board", params={"projectKeyOrId": key, "type": "scrum"}).get("values", [])
        board_id = boards[0]["id"] if boards else None
    sprint_ids = {}
    if board_id and not args.no_sprints:
        existing = {s["name"]: s["id"] for s in jira.call("GET", f"/rest/agile/1.0/board/{board_id}/sprint",
                                                          params={"maxResults": 100}).get("values", [])}
        for sp in data["sprints"]:
            if sp["name"] in existing:
                sprint_ids[sp["name"]] = existing[sp["name"]]
                continue
            created = jira.call("POST", "/rest/agile/1.0/sprint", {
                "name": sp["name"], "originBoardId": int(board_id), "goal": sp["goal"][:255],
                "startDate": sp["start"] + "T09:00:00.000Z", "endDate": sp["end"] + "T17:00:00.000Z"})
            sprint_ids[sp["name"]] = created["id"]
            print("Created sprint", sp["name"])

    created_keys = {}
    for issue in issues:
        label = "ums-" + issue["Issue Id"].lower()
        found = jira.call("POST", "/rest/api/3/search/jql", {"jql": f'project = "{key}" AND labels = "{label}"', "maxResults": 1, "fields": ["key"]})
        if found.get("issues"):
            created_keys[issue["Issue Id"]] = found["issues"][0]["key"]
            continue
        itype = issue["Issue Type"]
        if itype == "Sub-task":
            itype = subtask_type
        if itype not in types:
            print(f"! issue type {itype} not in project, skipping {issue['Issue Id']}")
            continue
        fields = {
            "project": {"key": key}, "issuetype": {"id": types[itype]}, "summary": issue["Summary"][:254],
            "description": adf(issue["Description"]), "priority": {"name": issue["Priority"]},
            "labels": [label] + [l.replace(" ", "-") for l in issue["Labels"] if l],
        }
        parent = created_keys.get(issue["Parent Id"])
        if parent:
            fields["parent"] = {"key": parent}
        if sp_field and issue["Story Points"] and issue["Issue Type"] == "Story":
            fields[sp_field] = float(issue["Story Points"])
        res = jira.call("POST", "/rest/api/3/issue", {"fields": fields})
        created_keys[issue["Issue Id"]] = res["key"]
        print(f"Created {res['key']:10} {issue['Issue Type']:8} {issue['Summary'][:70]}")
        if issue["Sprint"] in sprint_ids and issue["Issue Type"] != "Sub-task":
            jira.call("POST", f"/rest/agile/1.0/sprint/{sprint_ids[issue['Sprint']]}/issue", {"issues": [res["key"]]})

    with open(os.path.join(HERE, "jira_keys.json"), "w", encoding="utf-8") as fh:
        json.dump(created_keys, fh, indent=1)
    print(f"\nDone: {len(created_keys)} issues in {key}. Mapping saved to jira/jira_keys.json")


if __name__ == "__main__":
    main()
