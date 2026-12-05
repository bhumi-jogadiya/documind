function getToken() {
  return localStorage.getItem("token");
}

function setToken(token) {
  localStorage.setItem("token", token);
}

function logout() {
  localStorage.removeItem("token");
  window.location.href = "/app/";
}

function requireLogin() {
  if (!getToken()) {
    window.location.href = "/app/";
  }
}

function showMessage(element, text, isError) {
  element.textContent = text;
  element.className = "message " + (isError ? "error" : "success");
}

async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token) {
    headers["Authorization"] = "Bearer " + token;
  }

  const response = await fetch(path, { ...options, headers });

  if (response.status === 401 && token) {
    logout();
    throw new Error("Session expired. Please log in again.");
  }

  if (!response.ok) {
    let message = "Something went wrong";
    try {
      const data = await response.json();
      if (typeof data.detail === "string") {
        message = data.detail;
      } else if (Array.isArray(data.detail)) {
        message = data.detail.map((item) => item.msg).join(", ");
      }
    } catch (error) {
      // response had no JSON body
    }
    throw new Error(message);
  }

  if (response.status === 204) {
    return null;
  }
  return response.json();
}