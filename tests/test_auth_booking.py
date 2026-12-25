from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_signup_login_book_flow():
    # 1) Sign up
    r = client.post("/api/auth/signup", json={"email": "authflow@example.com", "password": "pw12345"})
    assert r.status_code == 200 and r.json()["ok"] is True

    # 2) Log in (TestClient keeps cookies)
    r = client.post("/api/auth/login", json={"email": "authflow@example.com", "password": "pw12345"})
    assert r.status_code == 200 and r.json().get("authenticated") is True

    # 3) Check "me"
    r = client.get("/api/auth/me")
    assert r.status_code == 200 and r.json().get("authenticated") is True

    # 4) Load slots for a day that won't collide with other tests
    r = client.get("/api/slots", params={"day": "2099-01-01"})
    assert r.status_code == 200
    slots = r.json()
    assert isinstance(slots, list) and len(slots) > 0

    s = slots[0]
    # 5) Book appointment; user_id is ignored because session is used
    r = client.post("/api/appointments", json={
        "user_id": 0, "slot_start": s["start"], "slot_end": s["end"]
    })
    assert r.status_code == 200
    payload = r.json()
    assert payload.get("appointment_id") and payload.get("queue_ticket_id")

    # 6) Queue should reflect the waiting ticket
    q = client.get("/api/queue").json()
    assert any(t["appointment_id"] == payload["appointment_id"] for t in q)
