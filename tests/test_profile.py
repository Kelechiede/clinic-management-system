from fastapi.testclient import TestClient

from app.main import app


def test_signup_saves_profile_and_profile_endpoint_returns_it():
    c = TestClient(app)
    r = c.post("/api/auth/signup", json={
        "email": "pat.lee@example.com", "password": "Test-Password-123",
        "full_name": "Pat Lee", "gender": "Female", "age": 22,
        "program_level": "PhD", "student_number": "S4242",
    })
    assert r.status_code == 200
    assert c.post("/api/auth/login", json={
        "email": "pat.lee@example.com", "password": "Test-Password-123"}).status_code == 200
    p = c.get("/api/my/profile").json()
    assert p["full_name"] == "Pat Lee"
    assert p["gender"] == "Female"
    assert p["age"] == 22
    assert p["program_level"] == "PhD"
    assert p["student_number"] == "S4242"


def test_profile_requires_login():
    assert TestClient(app).get("/api/my/profile").status_code == 401


def test_signup_rejects_bad_age_and_program():
    c = TestClient(app)
    base = {"email": "bad@example.com", "password": "Test-Password-123"}
    assert c.post("/api/auth/signup", json={**base, "age": 5}).status_code == 422
    assert c.post("/api/auth/signup", json={**base, "program_level": "Wizard"}).status_code == 422
