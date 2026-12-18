import { apiFetch, fmtMoney } from "../api.js";

const now = new Date();
let viewYear = now.getFullYear();
let viewMonth = now.getMonth() + 1;

export async function renderCalendar(container) {
  const data = await apiFetch(`/api/calendar/${viewYear}/${viewMonth}`);
  const monthLabel = new Date(viewYear, viewMonth - 1, 1).toLocaleString("en-US", {
    month: "long",
    year: "numeric"
  });

  const firstWeekday = new Date(viewYear, viewMonth - 1, 1).getDay();
  const eventsByDay = {};
  for (const ev of data.events) {
    const day = parseInt(ev.date.slice(8, 10), 10);
    eventsByDay[day] = eventsByDay[day] || [];
    eventsByDay[day].push(ev);
  }

  const dayHeaders = ["S", "M", "T", "W", "T", "F", "S"]
    .map((d) => `<div class="cal-day-head">${d}</div>`)
    .join("");
  const blanks = Array(firstWeekday).fill(`<div></div>`).join("");
  const cells = data.daily_balances
    .map((d, idx) => {
      const dayNum = idx + 1;
      const dots = (eventsByDay[dayNum] || [])
        .map((ev) => `<span class="dot ${ev.event_type}"></span>`)
        .join("");
      return `<div class="cal-cell"><span>${dayNum}</span><div class="cal-dots">${dots}</div></div>`;
    })
    .join("");

  container.innerHTML = `
    <div class="card">
      <div class="row">
        <button id="prev-m" class="icon-btn">‹</button>
        <div style="font-weight:700;">${monthLabel}</div>
        <button id="next-m" class="icon-btn">›</button>
      </div>
      <div class="row muted" style="margin-top:8px;">
        <span>Start: ${fmtMoney(data.starting_balance)}</span>
        <span>Lowest: ${fmtMoney(data.lowest_projected_balance)}</span>
      </div>
      <div class="calendar-grid">${dayHeaders}${blanks}${cells}</div>
    </div>
    <div style="font-weight:600;margin-top:4px;">Events This Month</div>
    <div id="cal-events" style="display:flex;flex-direction:column;gap:8px;"></div>
  `;

  const evList = container.querySelector("#cal-events");
  for (const ev of data.events) {
    const item = document.createElement("div");
    item.className = "card row";
    item.innerHTML = `
      <div>
        <div style="font-weight:600;">${ev.title}</div>
        <div class="muted">${ev.date} <span class="badge ${ev.status}">${ev.status.replace("_", " ")}</span></div>
      </div>
      <div style="font-weight:700;color:${ev.amount >= 0 ? "#34d399" : "#f8fafc"};">${fmtMoney(ev.amount)}</div>
    `;
    evList.appendChild(item);
  }

  container.querySelector("#prev-m").addEventListener("click", async () => {
    viewMonth -= 1;
    if (viewMonth < 1) { viewMonth = 12; viewYear -= 1; }
    await renderCalendar(container);
  });

  container.querySelector("#next-m").addEventListener("click", async () => {
    viewMonth += 1;
    if (viewMonth > 12) { viewMonth = 1; viewYear += 1; }
    await renderCalendar(container);
  });
}