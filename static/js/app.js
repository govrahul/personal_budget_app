import { getToken, setToken } from "./api.js";
import { renderEnvelopes } from "./views/envelopes.js";
import { renderTransactions } from "./views/transactions.js";
import { renderCalendar } from "./views/calendar.js";

const container = document.getElementById("app-content");
const titleEl = document.getElementById("view-title");
const tabs = document.querySelectorAll(".tab-btn");

const views = {
  envelopes: { title: "Envelopes", render: renderEnvelopes },
  transactions: { title: "Feed", render: renderTransactions },
  calendar: { title: "Calendar", render: renderCalendar }
};

let currentTab = "envelopes";

async function switchTab(tabName) {
  currentTab = tabName;
  tabs.forEach((btn) => btn.classList.toggle("active", btn.dataset.tab === tabName));
  titleEl.textContent = views[tabName].title;
  container.innerHTML = `<div class="card muted">Loading...</div>`;
  try {
    await views[tabName].render(container);
  } catch (err) {
    container.innerHTML = `<div class="card" style="color:#f87171;">Error: ${err.message}</div>`;
  }
}

tabs.forEach((btn) => {
  btn.addEventListener("click", () => switchTab(btn.dataset.tab));
});

document.getElementById("token-btn").addEventListener("click", () => {
  const next = prompt("Enter API Bearer Token:", getToken());
  if (next !== null) {
    setToken(next);
    switchTab(currentTab);
  }
});

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/static/sw.js").catch(() => {});
}

switchTab("envelopes");