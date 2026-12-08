// Course code: FRIDAY's sign-in screen and task list. Every fetch goes to this same address, so the browser sends the
// session cookie by itself (deck s2-w8-d5, note one-address). Typed words reach the page through textContent only.

const say = (text) => { document.querySelector("#status").textContent = text; };

async function api(path, body) {
  const options = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const res = await fetch(path, options);
  const data = res.status === 204 ? {} : await res.json().catch(() => ({}));
  return { res, data };
}

async function showTasks() {
  const { res, data } = await api("/api/tasks");
  const list = document.querySelector("#tasks");
  list.replaceChildren();
  if (!res.ok) return;
  for (const task of data.tasks) {
    const item = document.createElement("li");
    item.textContent = task.title + (task.done ? " (done)" : " ");
    if (!task.done) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = "Done";
      button.addEventListener("click", async () => { await api("/api/tasks/" + task.id + "/done", {}); showTasks(); });
      item.append(button);
    }
    list.append(item);
  }
}

async function showWho() {
  const { res, data } = await api("/api/me");
  document.querySelector("#signed-out").hidden = res.ok;
  document.querySelector("#signed-in").hidden = !res.ok;
  if (res.ok) {
    document.querySelector("#hello").textContent = "Signed in as " + data.name + ".";
    showTasks();
  }
}

document.querySelector("#login").addEventListener("submit", async (event) => {
  event.preventDefault();
  const { res, data } = await api("/api/login", {
    name: document.querySelector("#login-name").value,
    password: document.querySelector("#login-password").value,
  });
  if (res.status === 429) say("Too many wrong tries. Try again in " + res.headers.get("Retry-After") + " seconds.");
  else if (!res.ok) say(data.error || "That didn't work.");
  else { say(""); showWho(); }
});

document.querySelector("#signup").addEventListener("submit", async (event) => {
  event.preventDefault();
  const { res, data } = await api("/api/signup", {
    name: document.querySelector("#signup-name").value,
    password: document.querySelector("#signup-password").value,
    invite: document.querySelector("#signup-invite").value,
  });
  say(res.ok ? "Signed up. Now sign in." : (data.error || "Sign-up didn't work: check each box."));
});

document.querySelector("#new-task").addEventListener("submit", async (event) => {
  event.preventDefault();
  const box = document.querySelector("#task-title");
  const { res } = await api("/api/tasks", { title: box.value });
  if (res.ok) { box.value = ""; showTasks(); } else say("A task needs 1 to 100 characters.");
});

document.querySelector("#logout").addEventListener("click", async () => {
  await api("/api/logout", {});
  showWho();
});

showWho();
