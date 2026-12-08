"""FRIDAY online: the page, sign-in, tasks and the chat with tools, in one FastAPI app (Project 1, Week 8).

On your laptop, from the top folder of this repo:
    python -m uvicorn server.server:app --reload --port 8000        then open http://localhost:8000
On the host (the guide /tools/friday-online-setup.html walks you through it):
    uvicorn server.server:app --host 0.0.0.0 --port $PORT

Fill in the TODOs one at a time and run python -m pytest after each: every red test names the TODO it waits for.
Each TODO says which deck and card teach it.
"""
import hmac
import os
import time
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from server import accounts, auth, tools

ROOT = Path(__file__).parent.parent          # the top folder of the repo
MAX_FAILS = 5                                # wrong tries in a row before the door locks (lab-s2v2-door)
LOCK_SECONDS = 900                           # how long it stays locked: 15 minutes
FAILS = {}                                   # name -> (wrong tries in a row, locked until). In memory, like the lab's Door.
WRONG = {"error": "wrong name or password"}  # the same answer for a wrong password and an unknown name (spot leaky-login)

app = FastAPI(title="FRIDAY")


class SignupIn(BaseModel):
    name: str = Field(min_length=3, max_length=30)
    password: str              # its length is checked in signup(), because the contract asks for 400 there, not 422
    invite: str


class LoginIn(BaseModel):
    name: str
    password: str


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


def invites():
    """The invite codes that may sign up: yours (FRIDAY_INVITE) and our checker's (CONVERGE_TEST_KEY), from the host's settings."""
    return [v for v in (os.environ.get("FRIDAY_INVITE"), os.environ.get("CONVERGE_TEST_KEY")) if v]


# ------------------------------------------------------------------ the heartbeat, and your code word

@app.get("/health")
def health():
    return {"ok": True}          # no settings, no secrets, no model call: the host and our checker read only this


@app.get("/.well-known/converge", response_class=PlainTextResponse)
def code_word():
    """Your live app shows the code word from .converge (the project page asks for it), and nothing else from the repo."""
    path = ROOT / ".converge"
    if not path.exists():
        raise HTTPException(status_code=404)
    return path.read_text().strip()


# ------------------------------------------------------------------ the door

@app.post("/api/signup", status_code=201)
def signup(body: SignupIn):
    """Worked example: every answer the contract lists, with the status it asks for."""
    if len(body.password) < auth.MIN_PASSWORD:
        return JSONResponse({"error": f"use at least {auth.MIN_PASSWORD} characters"}, status_code=400)
    if not any(hmac.compare_digest(body.invite, code) for code in invites()):
        return JSONResponse({"error": "that invite code doesn't work"}, status_code=403)
    password_hash = auth.hash_password(body.password)
    db = accounts.open_db()
    try:
        user_id = accounts.add_user(db, body.name, password_hash)
    finally:              # finally runs even when a line above fails, so the connection always closes
        db.close()
    if user_id is None:
        return JSONResponse({"error": "that name is taken"}, status_code=409)
    return {"name": body.name}


@app.post("/api/login")
def login(body: LoginIn, response: Response):
    # TODO 2 (deck s2-w8-d4, note door-in-fastapi, fill cookie-fill, spot leaky-login; your lab-s2v2-door login):
    #   1. Locked? count, until = FAILS.get(body.name, (0, 0)). While time.time() < until, answer
    #      JSONResponse({"error": "locked"}, status_code=429, headers={"Retry-After": str(seconds left, at least 1)}),
    #      even when the password is right.
    #   2. user = accounts.find_user(db, body.name) (open_db(), and close it). No user, or not
    #      auth.check_password(body.password, user[2])? Count the wrong try (at MAX_FAILS in a row, lock the name for
    #      LOCK_SECONDS) and answer JSONResponse(WRONG, status_code=401): the same words either way.
    #   3. Right password: forget the name's wrong tries, make token = auth.new_token(),
    #      accounts.add_session(db, token, user[0], auth.SESSION_DAYS), then set the wristband cookie:
    #      response.set_cookie("session", token, httponly=True, secure=True, samesite="lax",
    #                          max_age=auth.SESSION_DAYS * 86400)
    #      and return {"name": user[1]}.
    now = time.time()
    failures, until = FAILS.get(body.name, (0, 0))
    if now < until:
        seconds = max(1, int(until - now))
        return JSONResponse({"error": "locked"}, status_code=429, headers={"Retry-After": str(seconds)})
    if until and now >= until:
        failures = 0

    db = accounts.open_db()
    try:
        user = accounts.find_user(db, body.name)
    finally:
        db.close()
    if user is None or not auth.check_password(body.password, user[2]):
        failures += 1
        locked_until = now + LOCK_SECONDS if failures >= MAX_FAILS else 0
        FAILS[body.name] = (failures, locked_until)
        return JSONResponse(WRONG, status_code=401)

    FAILS.pop(body.name, None)
    token = auth.new_token()
    db = accounts.open_db()
    try:
        accounts.add_session(db, token, user[0], auth.SESSION_DAYS)
    finally:
        db.close()
    response.set_cookie("session", token, httponly=True, secure=True, samesite="lax",
                        max_age=auth.SESSION_DAYS * 86400)
    return {"name": user[1]}


def current_user(request: Request):
    """A dependency: routes that say user=Depends(current_user) get (id, name), or the request stops here with 401."""
    # TODO 3 (deck s2-w8-d4, note door-in-fastapi): read the wristband with request.cookies.get("session").
    #   No cookie, or accounts.session_user(db, token) is None (unknown or expired)? Then
    #   raise HTTPException(status_code=401, detail="sign in first"). Otherwise return the row it found.
    #   Open the connection here and close it here: the route may run on another thread.
    token = request.cookies.get("session")
    if not token:
        raise HTTPException(status_code=401, detail="sign in first")
    db = accounts.open_db()
    try:
        user = accounts.session_user(db, token)
    finally:
        db.close()
    if user is None:
        raise HTTPException(status_code=401, detail="sign in first")
    return user


@app.post("/api/logout")
def logout(request: Request, user=Depends(current_user)):
    # TODO 4 (deck s2-w8-d4, reel wristband: "signing out cuts it off"; note door-in-fastapi):
    #   accounts.end_session(db, request.cookies.get("session")) so the old wristband stops working, then
    #   answer an empty 204: r = Response(status_code=204); r.delete_cookie("session"); return r
    db = accounts.open_db()
    try:
        accounts.end_session(db, request.cookies.get("session"))
    finally:
        db.close()
    r = Response(status_code=204)
    r.delete_cookie("session")
    return r


@app.get("/api/me")
def me(user=Depends(current_user)):
    return {"name": user[1]}


# ------------------------------------------------------------------ tasks: only ever the signed-in person's

@app.get("/api/tasks")
def get_tasks(user=Depends(current_user)):
    db = accounts.open_db()
    try:
        return {"tasks": accounts.list_tasks(db, user[0])}
    finally:
        db.close()


@app.post("/api/tasks", status_code=201)
def post_task(body: TaskIn, user=Depends(current_user)):
    db = accounts.open_db()
    try:
        return accounts.add_task(db, user[0], body.title)
    finally:
        db.close()


@app.post("/api/tasks/{task_id}/done")
def task_done(task_id: int, user=Depends(current_user)):
    db = accounts.open_db()
    try:
        done = accounts.finish_task(db, user[0], task_id)      # TODO 5 lives in server/accounts.py
    finally:
        db.close()
    if done is None:
        raise HTTPException(status_code=404, detail="no such task")   # not 403: Ana's tasks don't exist for Sam
    return done


# ------------------------------------------------------------------ the chat, with hands

@app.post("/api/chat")
def chat(body: ChatIn, user=Depends(current_user)):
    try:
        reply, called = tools.chat_with_tools(body.message, user[0])   # TODOs 6 to 9 live in server/tools.py
    except tools.ModelUnreachable:
        return JSONResponse({"error": "FRIDAY can't reach its model right now. Try again in a minute."}, status_code=503)
    return {"reply": reply, "tools_called": called}


# ------------------------------------------------------------------ the page, from the same address

# TODO 11 (deck s2-w8-d5, note one-address): serve the page from this same HTTPS address, so the browser sends the
#   session cookie with every fetch. Mount the web/ folder AFTER every route above (a mount at "/" catches every path
#   that reaches it), and only web/, never the repo's top folder: that would hand out .env and .git/config.
#       app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
