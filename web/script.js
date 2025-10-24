
const API_BASE = "http://localhost:8000/api";

const chatLog = document.getElementById("chatLog");
const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");
const imageInput = document.getElementById("imageInput");

const dataForm = document.getElementById("dataForm");
const dataQuestion = document.getElementById("dataQuestion");
const sqlBox = document.getElementById("sqlBox");
const tableBox = document.getElementById("tableBox");

const plotForm = document.getElementById("plotForm");
const plotQuestion = document.getElementById("plotQuestion");
const plotSql = document.getElementById("plotSql");
const plotImg = document.getElementById("plotImg");
const plotAskBox = document.getElementById("plotAskBox");
const plotAskForm = document.getElementById("plotAskForm");
const plotAskText = document.getElementById("plotAskText");

function addMessage(role, text) {
  const bubble = document.createElement("div");
  bubble.className = role === "user" ? "bg-blue-100 p-2 rounded w-fit" : "bg-gray-200 p-2 rounded w-fit";
  bubble.textContent = (role === "user" ? "You: " : "Assistant: ") + text;
  chatLog.appendChild(bubble);
  chatLog.scrollTop = chatLog.scrollHeight;
}

chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = chatInput.value.trim();
  if (!message) return;
  addMessage("user", message);

  const fd = new FormData();
  fd.append("message", message);
  for (const file of imageInput.files) fd.append("images", file);

  const resp = await fetch(`${API_BASE}/chat`, { method: "POST", body: fd });
  const data = await resp.json();
  addMessage("assistant", data.content || "[No content]");
  chatInput.value = "";
  imageInput.value = "";
});

dataForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = dataQuestion.value.trim();
  if (!question) return;
  sqlBox.textContent = "Thinking...";
  tableBox.innerHTML = "";

  const resp = await fetch(`${API_BASE}/data/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question })
  });
  const data = await resp.json();

  sqlBox.innerHTML = `<div class="font-mono bg-gray-100 p-2 rounded">SQL: ${escapeHtml(data.sql || "")}</div>`;

  if (data.columns && data.rows) {
    const table = document.createElement("table");
    table.className = "min-w-full text-sm border";
    const thead = document.createElement("thead");
    const trHead = document.createElement("tr");
    for (const c of data.columns) {
      const th = document.createElement("th");
      th.className = "border px-2 py-1 bg-gray-50";
      th.textContent = c;
      trHead.appendChild(th);
    }
    thead.appendChild(trHead);
    table.appendChild(thead);
    const tbody = document.createElement("tbody");
    for (const row of data.rows) {
      const tr = document.createElement("tr");
      for (const cell of row) {
        const td = document.createElement("td");
        td.className = "border px-2 py-1";
        td.textContent = cell;
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
    table.appendChild(tbody);
    tableBox.appendChild(table);
  } else {
    tableBox.textContent = "No rows.";
  }
});

plotForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = plotQuestion.value.trim();
  if (!question) return;
  plotSql.textContent = "Thinking...";
  plotImg.classList.add("hidden");
  plotAskBox.classList.add("hidden");

  const resp = await fetch(`${API_BASE}/data/plot`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question })
  });
  const data = await resp.json();
  if (data.image_b64) {
    plotImg.src = "data:image/png;base64," + data.image_b64;
    plotImg.dataset.b64 = data.image_b64;
    plotImg.classList.remove("hidden");
    plotAskBox.classList.remove("hidden");
  }
  plotSql.innerHTML = `<div class="font-mono bg-gray-100 p-2 rounded">SQL: ${escapeHtml(data.sql || "")}</div>`;
});

plotAskForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const msg = plotAskText.value.trim() || "Explain the main trend in this plot.";
  const fd = new FormData();
  fd.append("message", msg);
  const b64 = plotImg.dataset.b64 || "";
  if (b64) {
    const blob = b64ToBlob(b64, "image/png");
    fd.append("images", new File([blob], "plot.png", { type: "image/png" }));
  }
  const resp = await fetch(`${API_BASE}/chat`, { method: "POST", body: fd });
  const data = await resp.json();
  addMessage("user", msg + " [sent with chart]");
  addMessage("assistant", data.content || "[No content]");
  plotAskText.value = "";
});

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, m => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#039;"
  }[m]));
}

function b64ToBlob(b64Data, contentType="image/png", sliceSize=512) {
  const byteCharacters = atob(b64Data);
  const byteArrays = [];
  for (let offset = 0; offset < byteCharacters.length; offset += sliceSize) {
    const slice = byteCharacters.slice(offset, offset + sliceSize);
    const byteNumbers = new Array(slice.length);
    for (let i = 0; i < slice.length; i++) byteNumbers[i] = slice.charCodeAt(i);
    byteArrays.push(new Uint8Array(byteNumbers));
  }
  return new Blob(byteArrays, {type: contentType});
}
