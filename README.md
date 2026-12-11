# FRIDAY, online

My personal assistant is now live on the web: I can open it on my phone, restrict sign-ups with my invite code, and have it add tasks and check the weather for me.

(Put these opening lines in your own phrasing, and fill in FRIDAY's live URL plus a phone screenshot once deployed. A newcomer should be able to follow this README on its own.)

## 1. Bring in your Week 6 and Week 7 work

This starter template adds the Week 8 pieces. Copy these files over from your previous repositories:

* From Week 7: copy `friday_db.py` and all files inside `db/migrations/`. Leave the starter's `010_users.sql`, `011_sessions.sql`, and `012_task_owner.sql` alongside yours; your `migrate()` function runs them after your own migrations in numerical order. Those migrations expect your `tasks` table to include `id`, `title`, and `done` columns.
* From Week 6: move your chat frontend files (`index.html`, `style.css`, `app.js`, and `server-reply.js`) into `web/`. The fetch request belongs in `web/server-reply.js` (Week 6, TODO 8), rather than `app.js`. Because one origin now serves both the frontend and the backend, set `const SERVER = "";` and update `"/chat"` to `"/api/chat"` in `server-reply.js` so requests go to the current origin. Add a link to the starter's sign-in page `account.html`—for instance, `<p><a href="account.html">Sign in</a></p>` inside `index.html`.
* `/api/chat` returns `401` for unauthenticated requests, while Week 6's `server-reply.js` treats any unrecognized status as "FRIDAY's busy". Insert an extra check in `server-reply.js` right before the `422` check so the UI surfaces the real error:

```js
  if (res.status === 401) {
    yield "Sign in first: open account.html.";
    return;
  }

```

Next, run the tests. Until `friday_db.py` is in place, they stop right away and tell you which file to copy.

## 2. Install, on your computer

Python 3.12 or later is required. With your virtual environment activated in this directory, run:

```
python -m pip install -r requirements.txt

```

Created your virtual environment with `uv`? Because a `uv` `.venv` does not bundle its own `pip`, run `uv pip install -r requirements.txt` instead.

`requirements.txt` locks every dependency to an exact version so the hosting platform and grading checker install the exact same environment you tested. Whenever you add a dependency, install it with `pip install` and regenerate the lockfile via `pip freeze > requirements.txt` (or `uv pip freeze > requirements.txt` when using `uv`).

## 3. Run the tests

```
python -m pytest

```

Expect failures initially. Each failing test points to a TODO in `server/`, and each TODO references the lesson covering it. Begin with TODO 1: account registration depends on it, so most other tests block on it.

## 4. Start FRIDAY on your computer

Configure the environment variables in your shell first (in PowerShell, use `$env:MODEL_BASE_URL = "..."` and equivalent syntax for the rest). Unlike Week 6, this server has no fallback base URL—set `MODEL_BASE_URL` even when running Ollama, or every chat request will fail with `503` ("FRIDAY can't reach its model").

```
export MODEL_BASE_URL=http://localhost:11434/v1   # Ollama, or a base URL from the free options page
export MODEL_API_KEY=your-key                     # any text for Ollama
export FRIDAY_MODEL=the-model-name                # a model that can call tools
export FRIDAY_INVITE=pick-a-long-invite-code      # what a friend types to sign up
python -m uvicorn server.server:app --reload --port 8000

```

Go to `http://localhost:8000/account.html`, register using your invite code, and log in. Chrome and Firefox retain the `Secure` session cookie over `http://localhost`; if login doesn't persist, test in one of those browsers or deploy to your host.

Then message the chat with prompts like `"Please add a task: buy milk"` and `"Do I need an umbrella in Lisbon today?"`. Smaller and local models occasionally reply in plain text instead of invoking a tool. If yours behaves that way, choose a model whose provider documents tool-calling support.

## 5. Put it online

Follow the deployment guide on the Converge site at `/tools/friday-online-setup.html` (linked from the project page). Briefly: push this repository to GitHub, provision a free web service from it on your hosting provider, configure build command `pip install -r requirements.txt` and start command `uvicorn server.server:app --host 0.0.0.0 --port $PORT`, add all the environment variables above (along with `CONVERGE_TEST_KEY` from your project page) in your host's environment settings, and visit `/health`.

Because free hosting disks are reset whenever the app redeploys, restarts, or sleeps, `friday.db` starts blank again afterward—just register a new account. The automated live check registers, logs in, and runs all checks in a single session, so it still passes.

## 6. Run the contract check

Before running the official check, test locally against your machine or your deployed URL:

```
python contract_check.py friday-w8 http://localhost:8000 --key YOUR_TEST_KEY

```

Fetch `contract_check.py` from the project page (`/tools/contract_check.py`). Because it tests with sample inputs, passing it does not guarantee passing the official check.

## What is where

* `server/server.py`: HTTP routes (registration, login, logout, `/api/me`, tasks, chat), `/health`, and page serving.
* `server/auth.py`: password hashing and session token handling.
* `server/accounts.py`: SQL queries for users, sessions, and per-user tasks.
* `server/tools.py`: tool definitions, model invocation, and the tool-calling loop.
* `server/weather.py`: `get_weather` implementation using Open-Meteo, including timeout handling, `429` handling, response shape validation, and caching.
* `web/account.html`, `web/account.js`: sign-in page and task list UI.
* `tests/`: test suite with a mock model and mock weather service.
