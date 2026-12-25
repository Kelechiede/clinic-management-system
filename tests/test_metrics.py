# tests/test_metrics.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def make_user(email):
    r = client.post("/api/users", json={"email": email, "role": "student"})
    assert r.status_code == 200
    return r.json()["id"]

def test_metrics_counts_match_queue_states(staff):
    # Create three sequential, non-overlapping appointments
    u1 = make_user("m1@example.com")
    u2 = make_user("m2@example.com")
    u3 = make_user("m3@example.com")

    def book(uid, start, end):
        r = client.post("/api/appointments", json={"user_id": uid, "slot_start": start, "slot_end": end})
        assert r.status_code == 200

    book(u1, "2025-09-12T10:00:00", "2025-09-12T10:15:00")
    book(u2, "2025-09-12T10:15:00", "2025-09-12T10:30:00")
    book(u3, "2025-09-12T10:30:00", "2025-09-12T10:45:00")

    # Advance twice to get some state variety: waiting -> called -> in_room
    client.post("/api/queue/advance", headers={"X-Role": "staff"})
    client.post("/api/queue/advance", headers={"X-Role": "staff"})

    metrics = client.get("/api/metrics").json()["tickets"]
    # We should have at least one in_room or called and some waiting
    total_count = sum(metrics.values())
    assert total_count >= 3
    assert metrics["waiting"] >= 1
    assert (metrics["called"] + metrics["in_room"]) >= 1
