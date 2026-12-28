/* Set this to your deployed backend URL when the API is ready. */
const API_BASE = "";
const messages = document.querySelector("#messages");
const form = document.querySelector("#chat-form");
const promptInput = document.querySelector("#prompt");
const connection = document.querySelector("#connection");

function addMessage(role, text, label) {
  const node = document.createElement("div");
  node.className = "message " + role;
  const title = document.createElement("b");
  title.textContent = label || (role === "user" ? "ВЫ" : "AI FAMILY");
  const body = document.createElement("p");
  body.textContent = text;
  node.append(title, body);
  messages.append(node);
  messages.scrollTop = messages.scrollHeight;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = promptInput.value.trim();
  if (!text) return;
  addMessage("user", text, "ВЫ");
  promptInput.value = "";
  if (!API_BASE) {
    addMessage("system", "Сообщение пока не отправлено: backend API ещё не подключён. После развёртывания сервера укажите его адрес в переменной API_BASE в app.js.", "НАСТРОЙКА");
    return;
  }
  const button = form.querySelector("button");
  button.disabled = true;
  connection.textContent = "Отправка…";
  try {
    const response = await fetch(API_BASE.replace(/\/$/, "") + "/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text })
    });
    if (!response.ok) throw new Error("HTTP " + response.status);
    const data = await response.json();
    addMessage("system", data.reply || data.message || "Backend получил запрос, но не вернул текстовый ответ.");
    connection.textContent = "Backend подключён";
  } catch (error) {
    addMessage("system", "Не удалось связаться с backend. Проверьте адрес сервера и его доступность.");
    connection.textContent = "Ошибка подключения";
  } finally {
    button.disabled = false;
  }
});

if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
  window.addEventListener("load", () => navigator.serviceWorker.register("./sw.js").catch(() => {}));
}