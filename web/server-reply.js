const SERVER = "";

async function* serverReply(text, signal) {
  try {
    const res = await fetch(SERVER + "/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
      signal: signal // Allows the Stop button to cancel the request
    });

    if (res.status === 401) {
      yield "Sign in first: open account.html.";
      return;
    }
    if (res.status === 422) {
      yield "That message can't be sent: write 1 to 2,000 characters.";
      return;
    }
    if (!res.ok) {
      yield "FRIDAY's busy. Try again in a minute.";
      return;
    }

    const data = await res.json();
    const words = (data.reply || "").split(" ");
    for (let i = 0; i < words.length; i++) {
      yield (i === 0 ? "" : " ") + words[i];
      await new Promise((resolve) => setTimeout(resolve, 40));
    }
  } catch (error) {
    if (error.name === "AbortError") {
      throw error; // Let app.js handle the "stopped" message
    }
    throw new Error("Network error or server is down");
  }
}