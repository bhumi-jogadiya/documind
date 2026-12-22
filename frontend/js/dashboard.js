requireLogin();

const messageEl = document.getElementById("message");
const listEl = document.getElementById("doc-list");
const emptyEl = document.getElementById("empty");
const uploadForm = document.getElementById("upload-form");
const fileInput = document.getElementById("file-input");
const uploadBtn = document.getElementById("upload-btn");
const dropzone = document.getElementById("dropzone");
const fileNameEl = document.getElementById("file-name");
const summaryBox = document.getElementById("summary-box");
const summaryTitle = document.getElementById("summary-title");
const summaryText = document.getElementById("summary-text");

document.getElementById("logout-btn").addEventListener("click", logout);

function showSelectedFile() {
  const file = fileInput.files[0];
  fileNameEl.textContent = file ? file.name : "";
}

fileInput.addEventListener("change", showSelectedFile);

["dragenter", "dragover"].forEach((type) => {
  dropzone.addEventListener(type, (event) => {
    event.preventDefault();
    dropzone.classList.add("dragover");
  });
});

["dragleave", "drop"].forEach((type) => {
  dropzone.addEventListener(type, (event) => {
    event.preventDefault();
    dropzone.classList.remove("dragover");
  });
});

dropzone.addEventListener("drop", (event) => {
  if (event.dataTransfer.files.length > 0) {
    fileInput.files = event.dataTransfer.files;
    showSelectedFile();
  }
});

function makeButton(label, className, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.className = className;
  button.addEventListener("click", onClick);
  return button;
}

function fileBadge(filename) {
  const extension = filename.includes(".") ? filename.split(".").pop().toUpperCase() : "";
  return extension && extension.length <= 4 ? extension : "FILE";
}

function renderDocument(doc) {
  const item = document.createElement("li");
  item.className = "doc-item";

  const badge = document.createElement("div");
  badge.className = "doc-badge";
  badge.textContent = fileBadge(doc.filename);

  const info = document.createElement("div");
  info.className = "doc-info";
  const title = document.createElement("strong");
  title.textContent = doc.filename;
  const date = document.createElement("small");
  date.textContent = doc.created_at ? "Uploaded " + new Date(doc.created_at).toLocaleDateString() : "";
  info.append(title, date);

  const actions = document.createElement("div");
  actions.className = "actions";
  actions.append(
    makeButton("Chat", "btn", () => openChat(doc)),
    makeButton("Summary", "btn secondary", (event) => summarize(doc, event.target)),
    makeButton("Delete", "btn danger", () => removeDocument(doc))
  );

  item.append(badge, info, actions);
  listEl.append(item);
}

async function loadDocuments() {
  try {
    const docs = await apiFetch("/documents");
    listEl.textContent = "";
    emptyEl.hidden = docs.length > 0;
    docs.forEach(renderDocument);
  } catch (error) {
    showMessage(messageEl, error.message, true);
  }
}

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const file = fileInput.files[0];
  if (!file) {
    showMessage(messageEl, "Choose a PDF or TXT file first", true);
    return;
  }

  const data = new FormData();
  data.append("file", file);

  uploadBtn.disabled = true;
  uploadBtn.textContent = "Uploading...";
  try {
    await apiFetch("/documents/upload", { method: "POST", body: data });
    uploadForm.reset();
    showSelectedFile();
    showMessage(messageEl, "Uploaded successfully", false);
    await loadDocuments();
  } catch (error) {
    showMessage(messageEl, error.message, true);
  } finally {
    uploadBtn.disabled = false;
    uploadBtn.textContent = "Upload";
  }
});

async function summarize(doc, button) {
  const originalLabel = button.textContent;
  button.disabled = true;
  button.textContent = "Working...";
  try {
    const result = await apiFetch(`/documents/${doc.document_id}/summary`, { method: "POST" });
    summaryTitle.textContent = "Summary: " + doc.filename;
    renderRichText(summaryText, result.summary);
    summaryBox.hidden = false;
    summaryBox.scrollIntoView({ behavior: "smooth" });
  } catch (error) {
    showMessage(messageEl, error.message, true);
  } finally {
    button.disabled = false;
    button.textContent = originalLabel;
  }
}

async function removeDocument(doc) {
  if (!confirm(`Delete "${doc.filename}"? This also deletes its chats.`)) {
    return;
  }
  try {
    await apiFetch(`/documents/${doc.document_id}`, { method: "DELETE" });
    summaryBox.hidden = true;
    await loadDocuments();
  } catch (error) {
    showMessage(messageEl, error.message, true);
  }
}

async function openChat(doc) {
  try {
    const sessions = await apiFetch(`/chat/sessions?document_id=${doc.document_id}`);
    let session = sessions[0];
    if (!session) {
      session = await apiFetch("/chat/sessions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ document_id: doc.document_id }),
      });
    }
    window.location.href =
      `/app/chat.html?session=${session.session_id}&doc=${encodeURIComponent(doc.filename)}`;
  } catch (error) {
    showMessage(messageEl, error.message, true);
  }
}

loadDocuments();