import uuid

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql

from app.main import app


@pytest.fixture
def client(monkeypatch):
    # A fresh schema keeps tests away from the working library's public tables.
    schema = "test_" + uuid.uuid4().hex
    with psycopg.connect() as db:
        db.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
    monkeypatch.setenv("LIBRARY_TEST_SCHEMA", schema)
    try:
        with TestClient(app) as client:
            yield client
    finally:
        with psycopg.connect() as db:
            db.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


@pytest.fixture
def inventory(client):
    def post(path, body):
        response = client.post("/api/v1/" + path, json=body)
        assert response.status_code == 201, response.text
        return response.json()
    branch = post("locations", {"name": "Town Library", "kind": "branch"})
    van = post("locations", {"name": "Book Van", "kind": "mobile"})
    community = post("locations", {"name": "Community Hall", "kind": "community"})
    book = post("books", {"title": "A Test Book", "authors": "An Author"})
    member = post("members", {"name": "Test Reader", "email": "reader@example.test"})
    copy = post("copies", {"book_id": book["id"], "barcode": "TEST-1", "location_id": branch["id"]})
    return dict(branch=branch, van=van, community=community, book=book, member=member, copy=copy)
