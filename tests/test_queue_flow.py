from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def make_user(email="x@y.com"):
    r = client.post("/api/users", json={"email": email, "role": "student"})
    assert r.status_code == 200
    return r.json()["id"]


def book(uid):
    r = client.post("/api/appointments", json={
        "user_id": uid, "slot_start": "2025-09-12T10:00:00", "slot_end": "2025-09-12T10:15:00"
    })
    assert r.status_code == 200


def test_full_flow_advances_to_done(staff):
    book(make_user("flow@example.com"))
    for _ in range(3):  # waiting -> called -> in_room -> done
        assert client.post("/api/queue/advance").status_code == 200
    q = client.get("/api/queue").json()
    assert q[0]["state"] == "done"


def test_validation_email_and_time_window():
    r = client.post("/api/users", json={"email": "not-an-email", "role": "student"})
    assert r.status_code == 422
    uid = make_user("ok@example.com")
    r = client.post("/api/appointments", json={
        "user_id": uid, "slot_start": "2025-09-12T10:15:00", "slot_end": "2025-09-12T10:00:00"
    })
    assert r.status_code == 422


def test_staff_guard_blocks_anonymous():
    book(make_user("guard@example.com"))
    r = client.post("/api/queue/advance")
    assert r.status_code == 403


def test_staff_can_advance(staff):
    book(make_user("staff@example.com"))
    r = client.post("/api/queue/advance")
    assert r.status_code == 200
    assert r.json()["moved"] is True
