## Jira issue
SCRUM-<key> — <story title>

## What changed
-

## Database
- [ ] No schema change
- [ ] New migration `database/migrations/NNN_*.sql` (never edit an applied one) — DDL / data-only (circle one)
- [ ] Business rules added/changed (list BR-xx / EAV-xx):

## Definition of Done
- [ ] Acceptance criteria met and demonstrable
- [ ] Business rules enforced in the DB and covered by tests
- [ ] `python -m pytest` green locally and in CI
- [ ] Role-based access checked (403 for other roles)
- [ ] Docs / backlog updated (`python scrum/generate.py` if backlog changed)
- [ ] Reviewed by at least one other team member
