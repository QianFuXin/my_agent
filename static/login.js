const form = document.getElementById("loginForm");
const usernameInput = document.getElementById("username");
const passwordInput = document.getElementById("password");
const loginBtn = document.getElementById("loginBtn");
const errorEl = document.getElementById("loginError");

const TOKEN_KEY = "deep-agent-auth-token";

function showError(msg) {
  errorEl.textContent = msg;
  errorEl.style.display = "block";
}

function hideError() {
  errorEl.style.display = "none";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const username = usernameInput.value.trim();
  const password = passwordInput.value;

  if (!username || !password) {
    showError("请输入账号和密码");
    return;
  }

  hideError();
  loginBtn.disabled = true;
  loginBtn.textContent = "登录中...";

  try {
    const resp = await fetch("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });

    if (!resp.ok) {
      const data = await resp.json();
      showError(data.detail || "登录失败");
      return;
    }

    const data = await resp.json();
    window.localStorage.setItem(TOKEN_KEY, data.token);
    window.location.href = "/";
  } catch (_err) {
    showError("网络异常，请重试");
  } finally {
    loginBtn.disabled = false;
    loginBtn.textContent = "登 录";
  }
});
