# Contributing

1. Pick a story from the current sprint in Jira and move it to **In Progress**.
2. Create a branch: `git checkout -b feature/SCRUM-<key>-short-name`.
3. Commit with the Jira key: `git commit -m "SCRUM-<key> Describe the change"`.
4. Schema change? Add a **new** numbered file in `database/migrations/` — never edit an applied one.
5. Every business rule gets a DB constraint/trigger **and** a test in `tests/`.
6. Run `python -m pytest -q`; open a PR using the template; ask a teammate to review.
7. After merge, move the Jira issue to **Done**.

Backlog changes: edit `scrum/backlog.py`, then run `python scrum/generate.py` (CI fails if the generated files are stale).
See `docs/08_Teamwork.md` for the full working agreement.
