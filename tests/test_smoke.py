"""Every page renders for every role (no server errors)."""
import re

import pytest

USERS = ["admin", "registrar", "facilities", "hr.hana", "prof.smith", "prof.nour", "ta.omar",
         "student.sara", "student.youssef", "student.mona", "parent.ahmed"]


def crawl(client, start="/", limit=400):
    seen, todo, errors = set(), [start], []
    while todo and len(seen) < limit:
        url = todo.pop()
        if url in seen:
            continue
        seen.add(url)
        r = client.get(url)
        if r.status_code >= 500:
            errors.append((url, r.status_code))
            continue
        if r.status_code == 200 and r.mimetype == "text/html":
            for link in re.findall(r'href="(/[^"#]*)"', r.get_data(as_text=True)):
                if link.startswith("/logout") or link.startswith("/static"):
                    continue
                if link not in seen:
                    todo.append(link)
    return seen, errors


@pytest.mark.parametrize("username", USERS)
def test_all_pages_render(as_user, username):
    client = as_user(username)
    seen, errors = crawl(client)
    assert not errors, errors
    assert len(seen) > 10


def test_public_pages(client):
    assert client.get("/login").status_code == 200
    assert client.get("/facilities/admissions/apply").status_code == 200
    assert client.get("/").status_code == 302  # requires login
