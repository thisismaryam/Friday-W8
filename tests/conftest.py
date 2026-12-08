"""Shared set-up for FRIDAY's online tests. Course code: you don't need to change it.

Every test gets its own temporary database, its own invite code, a lockout that starts empty, a fast password
hash, and no network at all: the model and the weather service are fakes the tests control (deck s2-w6-d5,
reel fake; the monkeypatch card shows how a fake goes in). The client talks https, because the session cookie is
Secure and a browser (and FastAPI's TestClient) only sends a Secure cookie back over https.
"""
import json
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
if not (ROOT / "friday_db.py").exists() or not (ROOT / "db" / "migrations").is_dir():
    pytest.exit("README step 1: copy friday_db.py and the db/migrations/ files from your Week 7 repo into this one "
                "(keep the 010, 011 and 012 files from this starter next to yours), then run python -m pytest again.",
                returncode=1)

from fastapi.testclient import TestClient  # noqa: E402

from server import auth, server, tools, weather  # noqa: E402

INVITE = "test-invite-code"
PASSWORD = "correct horse battery staple"


@pytest.fixture(autouse=True)
def fresh(tmp_path, monkeypatch):
    monkeypatch.setenv("FRIDAY_DB", str(tmp_path / "friday-test.db"))
    monkeypatch.setenv("CONVERGE_TEST_KEY", INVITE)
    monkeypatch.delenv("FRIDAY_INVITE", raising=False)
    monkeypatch.setenv("MODEL_BASE_URL", "https://model.invalid/v1")
    monkeypatch.setenv("MODEL_API_KEY", "not-a-real-key")
    monkeypatch.setattr(auth, "ROUNDS", 1000)       # 600,000 rounds is right for real passwords, and slow for tests
    server.FAILS.clear()
    weather.CACHE.clear()

    def no_network(*args, **kwargs):
        raise AssertionError("a test tried to use the real network: fake the model and the weather instead")
    monkeypatch.setattr(urllib.request, "urlopen", no_network)


@pytest.fixture
def new_client():
    """new_client() gives a fresh browser: its own cookie jar, talking https."""
    return lambda: TestClient(server.app, base_url="https://testserver")


@pytest.fixture
def signed_in(new_client):
    """signed_in("ana") signs a new person up and in, and returns their client (the session cookie is in its jar)."""
    def make(name):
        c = new_client()
        r = c.post("/api/signup", json={"name": name, "password": PASSWORD, "invite": INVITE})
        assert r.status_code == 201, f"sign-up for {name} answered {r.status_code} {r.text}"
        r = c.post("/api/login", json={"name": name, "password": PASSWORD})
        assert r.status_code == 200, f"login for {name} answered {r.status_code} {r.text}"
        return c
    return make


class FakeModel:
    """Plays back scripted OpenAI-shape replies and keeps every request body it was sent."""
    def __init__(self, replies):
        self.replies, self.bodies = list(replies), []

    def __call__(self, url, body, key, timeout=20):
        self.bodies.append(json.loads(json.dumps(body)))
        assert self.replies, "the model was called again after it had already answered"
        return self.replies.pop(0)


def asks(*calls):
    """A model reply that asks for tools: asks(("call_1", "add_task", {"title": "buy milk"}), ...)."""
    return {"choices": [{"finish_reason": "tool_calls", "message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": i, "type": "function", "function": {"name": n, "arguments": a if isinstance(a, str) else json.dumps(a)}}
        for i, n, a in calls]}}]}


def says(text):
    """A model reply that answers in words."""
    return {"choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": text}}]}


@pytest.fixture
def fake_model(monkeypatch):
    """fake_model([asks(...), says("...")]) puts a FakeModel where the real model call would go."""
    def put(replies):
        m = FakeModel(replies)
        monkeypatch.setattr(tools, "post_json", m)
        return m
    return put
