"""Gemini is faked here with httpx.MockTransport, so these run offline."""
import json
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app

client = TestClient(app)
PHOTO = {"file": ("rx.png", b"fake image bytes", "image/png")}


@pytest.fixture(scope="module", autouse=True)
def started_app():
    with TestClient(app):
        yield


@pytest.fixture
def fake_gemini(monkeypatch):
    """Returns a function that installs a fake Gemini and gives back the list of requests it received."""
    real_client = httpx.AsyncClient

    def install(handler):
        seen = []

        def record(request):
            seen.append(request)
            return handler(request)

        monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key")
        monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: real_client(transport=httpx.MockTransport(record), **kw))
        return seen

    return install


def gemini_reply(text):
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})


def test_scan_returns_what_gemini_read(fake_gemini):
    medicine = {"medicine_name": "Azithromycin", "strength": "500mg", "dosage": "1 tablet"}
    answer = "```json\n" + json.dumps({"extracted_medicines": [medicine], "confidence_score": "High"}) + "\n```"
    seen = fake_gemini(lambda request: gemini_reply(answer))
    response = client.post("/prescription/scan", files=PHOTO)
    assert response.status_code == 200
    assert response.json()["data"]["extracted_medicines"] == [medicine]
    assert seen[0].url.host == "generativelanguage.googleapis.com"
    assert "test-key" not in str(seen[0].url)
    assert seen[0].headers["x-goog-api-key"] == "test-key"


def test_scan_tries_the_next_model_when_one_fails(fake_gemini):
    first = settings.gemini_models_list[0]
    seen = fake_gemini(
        lambda request: httpx.Response(503) if first in str(request.url) else gemini_reply('{"extracted_medicines": []}')
    )
    assert client.post("/prescription/scan", files=PHOTO).status_code == 200
    assert len(seen) == 2


@pytest.mark.parametrize("bad", [httpx.Response(500), gemini_reply("sorry, I cannot read this"), gemini_reply("[1, 2]")])
def test_failed_scan_never_invents_medicines(fake_gemini, bad):
    fake_gemini(lambda request: bad)
    response = client.post("/prescription/scan", files=PHOTO)
    assert response.status_code == 503
    assert "medicine_name" not in response.text


def test_chat_prompt_includes_the_saved_allergies(fake_gemini):
    email = f"chat_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/register", json={"name": "Asha", "email": email, "password": "password123"})
    token = client.post("/login", json={"email": email, "password": "password123"}).json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    client.put("/profile", json={"age": 40, "allergies": "Penicillin"}, headers=headers)

    seen = fake_gemini(lambda request: gemini_reply("ok"))
    client.post("/chat", json={"message": "What can I take for a sore throat?"}, headers=headers)
    assert "Allergies: Penicillin" in seen[0].content.decode()


def test_offline_chat_sends_red_flags_to_emergency():
    reply = client.post("/chat", json={"message": "I have chest pain"}).json()["data"]["response"]
    assert "108" in reply
    assert "Paracetamol" not in reply
