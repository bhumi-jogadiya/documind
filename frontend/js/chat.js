requireLogin();

const params = new URLSearchParams(window.location.search);
const sessionId = params.get("session");
if (!sessionId) {
  window.location.href = "/app/dashboard.html";
}

const messagesEl = document.getElementById("messages");
const form = document.getElementById("chat-form");
const questionInput = document.getElementById("question");
const sendBtn = document.getElementById("send-btn");
const messageEl = document.getElementById("message");

document.getElementById("chat-title").textContent = params.get("doc") || "Chat";

function addMessage(role, text, sources) {
  const bubble = document.createElement("div");
  bubble.className = "msg " + role;

  const paragraph = document.createElement("p");
  paragraph.textContent = text;
  bubble.append(paragraph);

  if (sources && sources.length > 0) {
    const box = document.createElement("div");
    box.className = "sources";
    box.append("Sources:");
    sources.forEach((source) => {
      const line = document.createElement("div");
      const page = source.page_number ? "Page " + source.page_number : "Page ?";
      line.textContent = page + ": " + source.snippet + "...";
      box.append(line);
    });
    bubble.append(box);
  }

  messagesEl.append(bubble);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return bubble;
}

async function loadHistory() {
  try {
    const history = await apiFetch(`/chat/sessions/${sessionId}/messages`);
    if (history.length === 0) {
      addMessage("assistant", "Hi! Ask me anything about this document.");
    }
    history.forEach((item) => addMessage(item.role, item.message));
  } catch (error) {
    showMessage(messageEl, error.message, true);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const question = questionInput.value.trim();
  if (question.length < 2) {
    return;
  }

  addMessage("user", question);
  questionInput.value = "";
  sendBtn.disabled = true;
  showMessage(messageEl, "", false);
  const pending = addMessage("assistant pending", "Thinking...");

  try {
    const result = await apiFetch(`/chat/sessions/${sessionId}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: question }),
    });
    pending.remove();
    addMessage("assistant", result.answer, result.sources);
  } catch (error) {
    pending.remove();
    showMessage(messageEl, error.message, true);
  } finally {
    sendBtn.disabled = false;
    questionInput.focus();
  }
});

async function exportChat(format) {
  try {
    const response = await fetch(`/chat/sessions/${sessionId}/export?format=${format}`, {
      headers: { Authorization: "Bearer " + getToken() },
    });
    if (!response.ok) {
      throw new Error("Could not export this chat");
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `documind_chat_${sessionId}.${format}`;
    link.click();
    URL.revokeObjectURL(url);
  } catch (error) {
    showMessage(messageEl, error.message, true);
  }
}

document.getElementById("export-md").addEventListener("click", () => exportChat("md"));
document.getElementById("export-txt").addEventListener("click", () => exportChat("txt"));

loadHistory();