import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from app.db import connect, migrate  # noqa: E402
from database.seed import seed  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    db_path = str(tmp_path / "test.sqlite3")
    conn = connect(db_path)
    migrate(conn)
    seed(conn)
    conn.close()
    app = create_app({"TESTING": True, "DATABASE": db_path, "SECRET_KEY": "test"})
    yield app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def conn(app):
    c = connect(app.config["DATABASE"])
    yield c
    c.close()


def login(client, username, password="password"):
    return client.post("/login", data={"username": username, "password": password}, follow_redirects=False)


@pytest.fixture()
def as_user(client):
    def _as(username):
        client.get("/logout")
        r = login(client, username)
        assert r.status_code == 302, f"login failed for {username}"
        return client
    return _as
