from fastapi.testclient import TestClient
from app.main import app
client = TestClient(app)

def make_user(email="cancel@example.com"):
    r = client.post("/api/users", json={"email": email, "role": "student"})
    return r.json()["id"]

def test_cancel_frees_slot():
    uid = make_user()
    r = client.post("/api/appointments", json={
        "user_id": uid, "slot_start": "2025-09-12T10:00:00", "slot_end": "2025-09-12T10:15:00"
    }); assert r.status_code == 200
    appt_id = r.json()["appointment_id"]
    # cancel
    r2 = client.delete(f"/api/appointments/{appt_id}"); assert r2.status_code == 204
    # slot should appear in slots
    slots = client.get("/api/slots", params={"day":"2025-09-12"}).json()
    assert any(s["start"].endswith("10:00:00") for s in slots)
