import { apiFetch, fmtMoney } from "../api.js";

export async function renderTransactions(container) {
  const [txs, envelopes] = await Promise.all([
    apiFetch("/api/transactions?limit=50"),
    apiFetch("/api/envelopes")
  ]);
  const envMap = Object.fromEntries(envelopes.map((e) => [e.id, e.name]));
  const today = new Date().toISOString().slice(0, 10);

  container.innerHTML = `
    <div class="card">
      <div style="font-weight:600;">Quick Log Expense</div>
      <form id="tx-form" class="form-grid">
        <input id="tx-merchant" placeholder="Merchant (e.g. Trader Joe's)" required />
        <input id="tx-amount" type="number" step="0.01" placeholder="Amount (negative for expense, e.g. -64.50)" required />
        <input id="tx-date" type="date" value="${today}" required />
        <select id="tx-env">
          <option value="">Auto-match by merchant rule</option>
          ${envelopes.map((e) => `<option value="${e.id}">${e.name}</option>`).join("")}
        </select>
        <button type="submit" class="primary-btn">Add Transaction</button>
      </form>
    </div>
    <div id="tx-list" style="display:flex;flex-direction:column;gap:8px;"></div>
  `;

  const listEl = container.querySelector("#tx-list");
  if (txs.length === 0) {
    listEl.innerHTML = `<div class="card muted">No transactions logged yet.</div>`;
  } else {
    for (const tx of txs) {
      const color = tx.amount >= 0 ? "#15803d" : "#18181b";
      const label = tx.envelope_id ? envMap[tx.envelope_id] || "Envelope" : "Unassigned / Split";
      const item = document.createElement("div");
      item.className = "card row";
      item.innerHTML = `
        <div>
          <div style="font-weight:600;">${tx.merchant}</div>
          <div class="muted">${tx.tx_date} · ${label}</div>
        </div>
        <div style="font-weight:700;color:${color};">${fmtMoney(tx.amount)}</div>
      `;
      listEl.appendChild(item);
    }
  }

  container.querySelector("#tx-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const envVal = container.querySelector("#tx-env").value;
    await apiFetch("/api/transactions", {
      method: "POST",
      body: JSON.stringify({
        account_id: 1,
        merchant: container.querySelector("#tx-merchant").value.trim(),
        amount: parseFloat(container.querySelector("#tx-amount").value),
        tx_date: container.querySelector("#tx-date").value,
        envelope_id: envVal ? parseInt(envVal, 10) : null
      })
    });
    await renderTransactions(container);
  });
}