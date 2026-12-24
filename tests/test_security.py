import uuid

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app)
OLD_DEFAULT_SECRET = "aarogyamitra_super_secret_jwt_key_2026_change_in_production"


@pytest.fixture(scope="module", autouse=True)
def started_app():
    with TestClient(app):
        yield


def make_user():
    email = f"sec_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/register", json={"name": "Sec User", "email": email, "password": "password123"})
    data = client.post("/login", json={"email": email, "password": "password123"}).json()["data"]
    return data["user"]["id"], {"Authorization": f"Bearer {data['access_token']}"}


def test_short_password_is_rejected():
    response = client.post("/register", json={"name": "Asha", "email": "a@example.com", "password": "short12"})
    assert response.status_code == 422


def test_wrong_password_is_rejected():
    email = f"sec_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/register", json={"name": "Asha", "email": email, "password": "password123"})
    assert client.post("/login", json={"email": email, "password": "password124"}).status_code == 401


@pytest.mark.parametrize("path", ["/me", "/profile", "/appointments", "/reminders", "/chat/history"])
def test_private_routes_need_a_token(path):
    assert client.get(path).status_code == 401


def test_token_signed_with_the_old_default_secret_is_rejected():
    user_id, _ = make_user()
    assert settings.SECRET_KEY != OLD_DEFAULT_SECRET
    forged = jwt.encode({"sub": str(user_id)}, OLD_DEFAULT_SECRET, algorithm="HS256")
    assert client.get("/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401


def test_users_cannot_read_each_others_reminders():
    _, owner = make_user()
    _, stranger = make_user()
    body = {"medicine_name": "Dolo 650", "dosage": "1 tablet", "frequency": "Once daily", "reminder_time": "08:00"}
    reminder_id = client.post("/reminders", json=body, headers=owner).json()["data"]["id"]
    assert client.get(f"/reminders/{reminder_id}", headers=owner).status_code == 200
    assert client.get(f"/reminders/{reminder_id}", headers=stranger).status_code == 404


def test_cors_only_allows_listed_origins():
    allowed = client.get("/health-status", headers={"Origin": "http://localhost:3000"})
    blocked = client.get("/health-status", headers={"Origin": "https://evil.example"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert "access-control-allow-origin" not in blocked.headers


def test_internal_errors_do_not_leak_details(monkeypatch):
    def boom(_symptoms):
        raise RuntimeError("secret database path")

    monkeypatch.setattr("app.routes.symptom.check_symptoms", boom)
    quiet_client = TestClient(app, raise_server_exceptions=False)
    response = quiet_client.post("/symptom-check", json={"symptoms": ["fever"]})
    assert response.status_code == 500
    assert "secret database path" not in response.text
