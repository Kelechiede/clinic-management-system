from fastapi.testclient import TestClient
from app.main import app
client = TestClient(app)

def test_slots_shows_free_windows():
    # with clean DB (fixture), day should have many free slots
    r = client.get("/api/slots", params={"day": "2025-09-12"})
    assert r.status_code == 200
    slots = r.json()
    assert isinstance(slots, list) and len(slots) > 0
