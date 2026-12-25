# tests/test_appointments.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def make_user(email="student@example.com"):
    r = client.post("/api/users", json={"email": email, "role": "student"})
    assert r.status_code == 200
    return r.json()["id"]

def test_overlap_rejected_409():
    uid = make_user("overlap1@example.com")
    # First booking ok
    r1 = client.post("/api/appointments", json={
        "user_id": uid, "slot_start": "2025-09-12T10:00:00", "slot_end": "2025-09-12T10:15:00"
    })
    assert r1.status_code == 200

    # Overlapping booking (10:10-10:25) -> 409
    r2 = client.post("/api/appointments", json={
        "user_id": uid, "slot_start": "2025-09-12T10:10:00", "slot_end": "2025-09-12T10:25:00"
    })
    assert r2.status_code == 409

def test_outside_hours_422():
    uid = make_user("hours@example.com")
    # 08:30 is before clinic open (09:00) -> 422
    r = client.post("/api/appointments", json={
        "user_id": uid, "slot_start": "2025-09-12T08:30:00", "slot_end": "2025-09-12T08:45:00"
    })
    assert r.status_code == 422
