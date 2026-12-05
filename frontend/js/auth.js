if (getToken()) {
  window.location.href = "/app/dashboard.html";
}

const loginForm = document.getElementById("login-form");
const signupForm = document.getElementById("signup-form");
const tabLogin = document.getElementById("tab-login");
const tabSignup = document.getElementById("tab-signup");
const messageEl = document.getElementById("message");

function showTab(which) {
  const isLogin = which === "login";
  loginForm.hidden = !isLogin;
  signupForm.hidden = isLogin;
  tabLogin.classList.toggle("active", isLogin);
  tabSignup.classList.toggle("active", !isLogin);
  showMessage(messageEl, "", false);
}

tabLogin.addEventListener("click", () => showTab("login"));
tabSignup.addEventListener("click", () => showTab("signup"));

async function login(email, password) {
  const body = new URLSearchParams({ username: email, password: password });
  const data = await apiFetch("/auth/login", { method: "POST", body: body });
  setToken(data.access_token);
  window.location.href = "/app/dashboard.html";
}

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await login(
      document.getElementById("login-email").value,
      document.getElementById("login-password").value
    );
  } catch (error) {
    showMessage(messageEl, error.message, true);
  }
});

signupForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const name = document.getElementById("signup-name").value;
  const email = document.getElementById("signup-email").value;
  const password = document.getElementById("signup-password").value;

  try {
    await apiFetch("/auth/signup", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: name, email: email, password: password }),
    });
    await login(email, password);
  } catch (error) {
    showMessage(messageEl, error.message, true);
  }
});