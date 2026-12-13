import logging
import os

import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def created_note_ids():
    """Track note IDs created during a test and clean them up afterward."""
    ids: list[int] = []
    yield ids
    for note_id in ids:
        db.delete_note(note_id)


def test_health_ok():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_db_user_is_not_superuser():
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT usesuper FROM pg_user WHERE usename = current_user")
            row = cur.fetchone()
    assert row is not None
    assert row["usesuper"] is False


def test_add_list_delete_note(created_note_ids):
    add_res = client.post("/api/notes", json={"content": "  Learn ss -tlnp  "})
    assert add_res.status_code == 201
    note = add_res.json()["note"]
    created_note_ids.append(note["id"])
    assert note["content"] == "Learn ss -tlnp"
    assert "created_at" in note

    list_res = client.get("/api/notes")
    assert list_res.status_code == 200
    ids = [item["id"] for item in list_res.json()["notes"]]
    assert note["id"] in ids

    del_res = client.delete(f"/api/notes/{note['id']}")
    assert del_res.status_code == 200
    assert del_res.json() == {"deleted": True}

    del_again = client.delete(f"/api/notes/{note['id']}")
    assert del_again.status_code == 404
    assert del_again.json() == {"error": "Note not found"}


def test_validation_rejects_bad_input_without_echoing():
    empty_res = client.post("/api/notes", json={"content": "   "})
    assert empty_res.status_code == 422
    assert empty_res.json() == {"error": "Invalid request"}

    marker = "SENSITIVE_INPUT_MARKER_" + ("x" * 500)
    long_res = client.post("/api/notes", json={"content": marker})
    assert long_res.status_code == 422
    assert long_res.json() == {"error": "Invalid request"}
    assert "SENSITIVE_INPUT_MARKER" not in long_res.text

    bad_field_res = client.post("/api/notes", json={"wrong": "do-not-echo-this"})
    assert bad_field_res.status_code == 422
    assert bad_field_res.json() == {"error": "Invalid request"}
    assert "do-not-echo-this" not in bad_field_res.text


def test_parameterized_sql_handles_sql_injection_payload(created_note_ids):
    payload = "'; DROP TABLE notes; --"
    res = client.post("/api/notes", json={"content": payload})
    assert res.status_code == 201
    note = res.json()["note"]
    created_note_ids.append(note["id"])
    assert note["content"] == payload

    # Table still works
    list_res = client.get("/api/notes")
    assert list_res.status_code == 200


def test_list_size_is_capped(created_note_ids):
    # Insert 105 notes directly and verify default list returns at most 100
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            for i in range(105):
                cur.execute(
                    "INSERT INTO notes (content) VALUES (%s) RETURNING id",
                    (f"cap-test-note-{i}",),
                )
                row = cur.fetchone()
                created_note_ids.append(row["id"])
        conn.commit()

    res = client.get("/api/notes")
    assert res.status_code == 200
    assert len(res.json()["notes"]) == 100

    over_limit = client.get("/api/notes?limit=101")
    assert over_limit.status_code == 422
    assert over_limit.json() == {"error": "Invalid request"}


def test_db_failure_leaks_no_details(monkeypatch, caplog):
    fake_password = "super-secret-db-password-999"
    fake_port = "59999"
    real_host = os.environ.get("PGHOST", "")
    real_db = os.environ.get("PGDATABASE", "")
    real_user = os.environ.get("PGUSER", "")

    monkeypatch.setenv("PGPASSWORD", fake_password)
    monkeypatch.setenv("PGPORT", fake_port)

    with caplog.at_level(logging.ERROR):
        res = client.get("/api/notes")

    assert res.status_code == 503
    assert res.json() == {"error": "Database unavailable"}

    body = res.text
    for forbidden in (
        fake_password,
        fake_port,
        "psycopg",
        "OperationalError",
        "Traceback",
        "SELECT",
        "notes",
    ):
        assert forbidden not in body

    for env_val in (real_host, real_db, real_user):
        if env_val:
            assert env_val not in body

    assert fake_password not in caplog.text
