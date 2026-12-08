const chatBox = document.getElementById("chat-box");
const userInput = document.getElementById("user-input");
const sendBtn = document.getElementById("send-btn");
const stopBtn = document.getElementById("stop-btn");

let currentAbortController = null;

function appendMessage(text, sender) {
    const msgDiv = document.createElement("div");
    msgDiv.classList.add("message", sender);
    msgDiv.textContent = text;
    chatBox.appendChild(msgDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
    return msgDiv;
}

async function handleSend() {
    const text = userInput.value.trim();
    if (!text) return;

    appendMessage(text, "user");
    userInput.value = "";
    sendBtn.disabled = true;
    stopBtn.style.display = "inline-block";

    const botDiv = appendMessage("...", "bot");
    let botText = "";

    currentAbortController = new AbortController();

    try {
        for await (const chunk of serverReply(text, currentAbortController.signal)) {
            botText += chunk;
            botDiv.textContent = botText;
            chatBox.scrollTop = chatBox.scrollHeight;
        }
    } catch (error) {
        if (error.name === "AbortError") {
            botDiv.textContent = botText + " (stopped)";
        } else {
            botDiv.textContent = "Something went wrong. Try again.";
        }
    } finally {
        sendBtn.disabled = false;
        stopBtn.style.display = "none";
        currentAbortController = null;
    }
}

sendBtn.addEventListener("click", handleSend);
userInput.addEventListener("keypress", (e) => {
    if (e.key === "Enter") handleSend();
});
stopBtn.addEventListener("click", () => {
    if (currentAbortController) currentAbortController.abort();
});