"""FRIDAY online: the boss at the door, at home. Run from the top folder of the repo:

    python -m pytest

Each test plays one knock from the live check, with a fake model and a fake weather service (never the network).
They fail until you fill in the TODOs, and each message names the TODO to look at. Add your own: m4 asks for at
least seven tests in this file, and a bug you find is a test you can write.
"""
import json
import urllib.error

from conftest import INVITE, PASSWORD, asks, says
from server import tools, weather

PRIVATE = ["/api/me", "/api/tasks", "/api/chat"]


def test_health_answers_ok_and_holds_no_secrets(new_client, monkeypatch):
    monkeypatch.setenv("MODEL_API_KEY", "sk-very-secret-value-0123456789")
    r = new_client().get("/health")
    assert r.status_code == 200 and r.json() == {"ok": True}, f'/health must answer exactly {{"ok": true}}, got {r.status_code} {r.text}'
    assert "secret" not in r.text and "model" not in r.text.lower(), f"/health must hold no settings or secrets, got {r.text}"


def test_signup_needs_a_long_password_and_the_invite(new_client):
    c = new_client()
    short = c.post("/api/signup", json={"name": "ana", "password": "tiny", "invite": INVITE})
    assert short.status_code == 400, f"a password under 15 characters gets 400, got {short.status_code}"
    stranger = c.post("/api/signup", json={"name": "ana", "password": PASSWORD, "invite": "guess"})
    assert stranger.status_code == 403, f"a wrong invite gets 403, got {stranger.status_code}"
    ok = c.post("/api/signup", json={"name": "ana", "password": PASSWORD, "invite": INVITE})
    assert ok.status_code == 201 and ok.json() == {"name": "ana"}, f"TODO 1 in server/auth.py: sign-up stores a hash, got {ok.status_code} {ok.text}"
    again = c.post("/api/signup", json={"name": "ana", "password": PASSWORD, "invite": INVITE})
    assert again.status_code == 409, f"a name that is taken gets 409, got {again.status_code}"


def test_passwords_are_stored_as_salted_hashes():
    from server import auth
    stored = auth.hash_password(PASSWORD)
    assert isinstance(stored, str) and PASSWORD not in stored and stored.count("$") == 1, (
        f"TODO 1 in server/auth.py: store 'salt_hex$hash_hex', never the password; got {stored!r}")
    assert stored != auth.hash_password(PASSWORD), "TODO 1: a new random salt each time, so the same password gives a different hash"
    assert auth.check_password(PASSWORD, stored) is True, "TODO 1: check_password should say True for the right password"
    assert auth.check_password(PASSWORD + "x", stored) is False, "TODO 1: check_password should say False for a wrong one"


def test_private_routes_answer_401_without_a_session(new_client):
    c = new_client()
    for path in PRIVATE:
        r = c.post(path, json={"message": "hi", "title": "x"}) if path != "/api/me" else c.get(path)
        assert r.status_code == 401, f"TODO 3 in server/server.py: {path} without a session cookie must answer 401, got {r.status_code}"
    assert c.get("/api/tasks").status_code == 401, "TODO 3: GET /api/tasks without a session must answer 401"
    assert c.post("/api/tasks/1/done").status_code == 401, "TODO 3: marking a task done without a session must answer 401"


def test_login_sets_a_safe_cookie_and_logout_ends_it(new_client):
    c = new_client()
    c.post("/api/signup", json={"name": "sam", "password": PASSWORD, "invite": INVITE})
    r = c.post("/api/login", json={"name": "sam", "password": PASSWORD})
    assert r.status_code == 200 and r.json() == {"name": "sam"}, f"TODO 2 in server/server.py: login answers 200 {{\"name\": ...}}, got {r.status_code} {r.text}"
    cookie = r.headers.get("set-cookie", "")
    token = c.cookies.get("session") or ""
    assert len(token) >= 32, f"TODO 2: the session cookie holds a long random token (auth.new_token()), got {cookie!r}"
    for flag in ("HttpOnly", "Secure", "SameSite=lax"):
        assert flag.lower() in cookie.lower(), f"TODO 2: the session cookie needs {flag}, got {cookie!r}"
    assert c.get("/api/me").json() == {"name": "sam"}, "TODO 3: with the cookie, /api/me names the signed-in person"
    out = c.post("/api/logout")
    assert out.status_code == 204, f"TODO 4 in server/server.py: logout answers 204, got {out.status_code}"
    old = new_client().get("/api/me", headers={"cookie": "session=" + token})   # a copy of the old wristband
    assert old.status_code == 401, "TODO 4: after logout the old wristband must stop working (401)"


def test_wrong_password_and_unknown_name_get_the_same_answer(signed_in, new_client):
    signed_in("ana")
    c = new_client()
    wrong = c.post("/api/login", json={"name": "ana", "password": "not the right password"})
    nobody = c.post("/api/login", json={"name": "nobody", "password": "not the right password"})
    assert wrong.status_code == 401 and wrong.json() == {"error": "wrong name or password"}, (
        f"TODO 2 in server/server.py: a wrong password gets 401 {{\"error\": \"wrong name or password\"}}, got {wrong.status_code} {wrong.text}")
    assert nobody.status_code == 401 and nobody.text == wrong.text, (
        f"TODO 2: an unknown name gets exactly the same answer as a wrong password, got {nobody.status_code} {nobody.text}")


def test_the_sixth_wrong_try_in_a_row_gets_429_with_retry_after(signed_in, new_client):
    signed_in("ana")
    c = new_client()
    for n in range(5):
        r = c.post("/api/login", json={"name": "ana", "password": "wrong guess number " + str(n)})
        assert r.status_code == 401, f"TODO 2 in server/server.py: wrong try {n + 1} gets 401, got {r.status_code}"
    locked = c.post("/api/login", json={"name": "ana", "password": PASSWORD})
    assert locked.status_code == 429, f"TODO 2: after 5 wrong tries the door stays locked, even for the right password; got {locked.status_code}"
    assert int(locked.headers.get("retry-after", "0")) > 0, f"TODO 2: the 429 says when to try again in a Retry-After header, got {dict(locked.headers)}"


def test_b_cannot_see_or_finish_as_task(signed_in):
    ana, ben = signed_in("ana"), signed_in("ben")
    t = ana.post("/api/tasks", json={"title": "ana's secret plan"})
    assert t.status_code == 201, f"POST /api/tasks for a signed-in person answers 201, got {t.status_code} {t.text}"
    task_id = t.json()["id"]
    assert ben.get("/api/tasks").json() == {"tasks": []}, "Ben's list must never show Ana's task (WHERE user_id = ?)"
    r = ben.post(f"/api/tasks/{task_id}/done")
    assert r.status_code == 404, f"TODO 5 in server/accounts.py: Ben finishing Ana's task gets 404, got {r.status_code}"
    r = ana.post(f"/api/tasks/{task_id}/done")
    assert r.status_code == 200 and r.json() == {"id": task_id, "done": True}, f"TODO 5: Ana can finish her own task, got {r.status_code} {r.text}"


def test_the_model_sees_both_tool_cards(signed_in, fake_model):
    c = signed_in("ana")
    m = fake_model([says("Hello!")])
    c.post("/api/chat", json={"message": "hello"})
    assert m.bodies, "TODO 8 in server/tools.py: /api/chat should call the model through call_model"
    sent = m.bodies[0]
    names = [t.get("function", {}).get("name") for t in sent.get("tools", [])]
    assert names == ["add_task", "get_weather"], f"TODO 7 (send body['tools']) and TODO 6 (the get_weather card): the model was shown {names}"
    card = sent["tools"][1]
    assert card["type"] == "function" and set(card["function"]["parameters"]["required"]) == {"latitude", "longitude"}, (
        f"TODO 6: get_weather's parameters need latitude and longitude, both required; got {card}")
    assert sent["messages"][0]["role"] == "system" and sent["messages"][-1] == {"role": "user", "content": "hello"}, (
        f"TODO 8: start with the system message, then the person's message; got {sent['messages']}")


def test_an_add_task_request_adds_the_task_and_answers_with_the_same_id(signed_in, fake_model):
    c = signed_in("ana")
    m = fake_model([asks(("call_7", "add_task", {"title": "buy milk"})), says("Added buy milk.")])
    r = c.post("/api/chat", json={"message": "Please add a task: buy milk"})
    assert r.status_code == 200, f"TODO 8 in server/tools.py: /api/chat answers 200, got {r.status_code} {r.text}"
    assert r.json() == {"reply": "Added buy milk.", "tools_called": [{"name": "add_task", "ok": True}]}, f"TODO 8: got {r.json()}"
    assert len(m.bodies) == 2, f"TODO 8: after a tool ask, send the result and call the model again; it was called {len(m.bodies)} time(s)"
    second = m.bodies[1]["messages"]
    assert second[-2].get("tool_calls"), "TODO 8 (spot lost-ask): keep the model's own reply, tool_calls included, in the messages"
    assert second[-1]["role"] == "tool" and second[-1]["tool_call_id"] == "call_7", (
        f"TODO 9: the result goes back as role tool with the ask's id, call_7; got {second[-1]}")
    assert [t["title"] for t in c.get("/api/tasks").json()["tasks"]] == ["buy milk"], "the task must be saved for Ana"


def test_a_broken_tool_gives_an_error_result_not_a_crash(signed_in, fake_model):
    c = signed_in("ana")
    m = fake_model([asks(("call_1", "add_task", "{not json"), ("call_2", "delete_everything", {}),
                         ("call_3", "add_task", {"title": ""})), says("Sorry, I couldn't do that.")])
    r = c.post("/api/chat", json={"message": "do something odd"})
    assert r.status_code == 200, f"TODO 9 in server/tools.py: a broken tool call must not crash /api/chat, got {r.status_code}"
    assert r.json()["tools_called"] == [{"name": "add_task", "ok": False}, {"name": "delete_everything", "ok": False}, {"name": "add_task", "ok": False}], (
        f"TODO 9: each broken call is listed with ok false; got {r.json()['tools_called']}")
    results = [x for x in m.bodies[1]["messages"] if x["role"] == "tool"]
    assert [x["tool_call_id"] for x in results] == ["call_1", "call_2", "call_3"], f"TODO 9: every ask still gets an answer with its id; got {results}"
    assert all("error" in x["content"].lower() for x in results), f"TODO 9: say what went wrong in each result; got {results}"


def test_chat_answers_503_when_the_model_is_down(signed_in, monkeypatch):
    c = signed_in("ana")

    def down(url, body, key, timeout=20):
        raise tools.ModelUnreachable("no answer")
    monkeypatch.setattr(tools, "post_json", down)
    r = c.post("/api/chat", json={"message": "hello"})
    assert r.status_code == 503 and "error" in r.json(), f"TODO 8: when the model can't be reached, /api/chat answers 503; got {r.status_code} {r.text}"


def test_get_weather_checks_the_reply_caches_it_and_survives_429(monkeypatch):
    calls = []
    replies = [(429, {"Retry-After": "30"}, ""),
               (200, {}, json.dumps({"current": {"temperature_2m": 14.2, "precipitation": 0.8}})),
               (200, {}, json.dumps({"current": {"temperature_2m": "warm", "precipitation": 0}}))]

    def fake_fetch(url, timeout):
        calls.append(url)
        assert timeout, "TODO 10: always pass a timeout"
        return replies.pop(0)
    clock = [1000.0]
    busy = weather.get_weather(38.72, -9.14, fake_fetch, lambda: clock[0], weather.CACHE)
    assert busy.get("ok") is False and busy.get("retry_after") == 30, f"TODO 10 in server/weather.py: a 429 says when to try again, got {busy}"
    good = weather.get_weather(38.72, -9.14, fake_fetch, lambda: clock[0], weather.CACHE)
    assert good == {"ok": True, "temp_c": 14.2, "rain_mm": 0.8}, f"TODO 10: got {good}"
    assert "latitude=38.72" in calls[1] and "longitude=-9.14" in calls[1], f"TODO 10: build the address with weather_url, got {calls[1]}"
    clock[0] += 60
    again = weather.get_weather(38.72, -9.14, fake_fetch, lambda: clock[0], weather.CACHE)
    assert again == good and len(calls) == 2, "TODO 10: a second ask within five minutes comes from the cache, with no new call"
    clock[0] += 600
    odd = weather.get_weather(38.72, -9.14, fake_fetch, lambda: clock[0], weather.CACHE)
    assert odd.get("ok") is False and "shape" in odd.get("error", ""), f"TODO 10: a number that arrives as text is a shape error, got {odd}"


def test_the_real_fetch_turns_a_429_into_an_answer(monkeypatch):
    def busy(url, timeout):
        raise urllib.error.HTTPError(url, 429, "Too Many Requests", {"Retry-After": "30"}, None)
    monkeypatch.setattr(weather.urllib.request, "urlopen", busy)
    status, headers, body = weather.fetch("https://api.open-meteo.com/v1/forecast?latitude=0&longitude=0", timeout=5)
    assert status == 429 and headers.get("Retry-After") == "30", f"fetch hands back a 429 as an answer, got {status} {headers}"


def test_the_page_comes_from_the_same_address_and_private_files_do_not(new_client):
    c = new_client()
    page = c.get("/account.html")
    assert page.status_code == 200 and "<form" in page.text, f"TODO 11 in server/server.py: mount web/ so /account.html is served, got {page.status_code}"
    for path in ("/.env", "/.git/config", "/server/server.py", "/friday_db.py"):
        assert c.get(path).status_code == 404, f"TODO 11: {path} must answer 404: mount only web/, never the repo's top folder"
