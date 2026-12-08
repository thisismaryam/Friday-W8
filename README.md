# FRIDAY, online

My assistant, live on the internet: I open it from my phone, only people with my invite code can sign in, and it can add tasks and check the weather for me.

(Rewrite these lines in your own words, and add FRIDAY's live address and a phone screenshot once it's up. A stranger should be able to follow this page with nothing else.)

## 1. Bring in your Week 6 and Week 7 work

This starter holds the new Week 8 parts. Copy these in from your earlier repos:

- From Week 7: `friday_db.py` and every file in `db/migrations/`. Keep the starter's `010_users.sql`, `011_sessions.sql` and `012_task_owner.sql` next to yours: your `migrate()` runs them after your own files, in number order. They expect your `tasks` table to have `id`, `title` and `done` columns.
- From Week 6: your chat page (`index.html`, `style.css`, `app.js` and `server-reply.js`) into `web/`. The fetch lives in `web/server-reply.js` (Week 6, TODO 8), not in `app.js`. The same address now serves the page and the server, so in `server-reply.js` set `const SERVER = "";` and change `"/chat"` to `"/api/chat"`: the page then asks the address it came from. Add a link to `account.html`, the sign-in page in this starter, for example `<p><a href="account.html">Sign in</a></p>` in `index.html`.
- `/api/chat` answers 401 to someone who isn't signed in, and Week 6's `server-reply.js` shows any answer it doesn't know as "FRIDAY's busy". Add one more check in `server-reply.js`, just before the 422 one, so the page says what is really wrong:

```js
  if (res.status === 401) {
    yield "Sign in first: open account.html.";
    return;
  }
```

Then run the tests. Until `friday_db.py` is here they stop at once and say what to copy.

## 2. Install, on your computer

You need Python 3.12 or newer. With your virtual environment active, in this folder:

```
python -m pip install -r requirements.txt
```

Made your virtual environment with uv? A uv `.venv` has no pip of its own, so install with `uv pip install -r requirements.txt` instead.

`requirements.txt` pins every package to an exact version, so the host and our checker install exactly what you tested. If you add a package, `pip install` it, then `pip freeze > requirements.txt` again (with uv: `uv pip freeze > requirements.txt`).

## 3. Run the tests

```
python -m pytest
```

They are red at first. Each failure names a TODO in `server/`, and each TODO names the lesson that teaches it. Start with TODO 1: sign-up needs it, so most tests wait for it.

## 4. Start FRIDAY on your computer

Set the settings in your terminal first (PowerShell: `$env:MODEL_BASE_URL = "..."`, and so on). Unlike Week 6, this server has no default address: set `MODEL_BASE_URL` even for Ollama, or every chat answers 503 "FRIDAY can't reach its model".

```
export MODEL_BASE_URL=http://localhost:11434/v1   # Ollama, or a base URL from the free options page
export MODEL_API_KEY=your-key                     # any text for Ollama
export FRIDAY_MODEL=the-model-name                # a model that can call tools
export FRIDAY_INVITE=pick-a-long-invite-code      # what a friend types to sign up
python -m uvicorn server.server:app --reload --port 8000
```

Open http://localhost:8000/account.html, sign up with your invite code, and sign in. Chrome and Firefox keep the `Secure` session cookie on `http://localhost`; if sign-in seems to forget you, try one of those, or try it on your host.

Then ask the chat "Please add a task: buy milk" and "Do I need an umbrella in Lisbon today?". Small and local models sometimes answer in words instead of asking for a tool. If yours does, pick a model its provider says can call tools.

## 5. Put it online

Follow the online guide on the Converge site, `/tools/friday-online-setup.html` (the project page links it). In short: push this repo to GitHub, create a free web service from it on your host, set the build command `pip install -r requirements.txt` and the start command `uvicorn server.server:app --host 0.0.0.0 --port $PORT`, put every setting above (plus `CONVERGE_TEST_KEY` from your project page) in the host's environment variables, and open `/health`.

A free host's disk is wiped when the app redeploys, restarts or naps, so `friday.db` starts empty again after that: sign up again. Our live check signs up, signs in and checks everything in one visit, so it passes anyway.

## 6. Run the contract check

Before the real check, try the local one against your laptop or your live address:

```
python contract_check.py friday-w8 http://localhost:8000 --key YOUR_TEST_KEY
```

Download `contract_check.py` from the project page (`/tools/contract_check.py`). It uses sample inputs, so passing it does not guarantee the real check.

## What is where

- `server/server.py`: the routes (sign-up, log-in, log-out, `/api/me`, tasks, chat), `/health`, and the page.
- `server/auth.py`: password hashes and session tokens.
- `server/accounts.py`: the SQL for people, sessions and each person's tasks.
- `server/tools.py`: the tool cards, the model call and the tool loop.
- `server/weather.py`: `get_weather`, with Open-Meteo, a timeout, 429s, shape checks and a cache.
- `web/account.html`, `web/account.js`: the sign-in page and task list.
- `tests/`: the tests, with a fake model and a fake weather service.
