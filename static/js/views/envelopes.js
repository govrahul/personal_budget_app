import { apiFetch, fmtMoney } from "../api.js";

export async function renderEnvelopes(container) {
  const envelopes = await apiFetch("/api/envelopes");
  const totalAvailable = envelopes.reduce((sum, e) => sum + e.current_balance, 0);

  container.innerHTML = `
    <div class="card">
      <div class="muted">Total Assigned Across Envelopes</div>
      <div style="font-size:1.7rem;font-weight:700;margin:4px 0 10px;">${fmtMoney(totalAvailable)}</div>
      <button id="paycheck-btn" class="primary-btn">+ Distribute Semi-Monthly Paycheck ($3,630)</button>
    </div>
    <div id="env-list" style="display:flex;flex-direction:column;gap:10px;"></div>
  `;

  const listEl = container.querySelector("#env-list");
  for (const env of envelopes) {
    const pct = env.monthly_target > 0 ? Math.min(100, Math.max(0, (env.current_balance / env.monthly_target) * 100)) : 0;
    const barColor = env.current_balance < 0 ? "#b91c1c" : pct < 25 ? "#a16207" : "#18181b";
    const card = document.createElement("div");
    card.className = "card";
    card.innerHTML = `
      <div class="row">
        <div>
          <div style="font-weight:600;">${env.name}</div>
          <div class="muted">${env.group_name}</div>
        </div>
        <div style="text-align:right;">
          <div style="font-weight:700;">${fmtMoney(env.current_balance)}</div>
          <div class="muted">of ${fmtMoney(env.monthly_target)}</div>
        </div>
      </div>
      <div class="progress-track">
        <div class="progress-fill" style="width:${pct}%;background:${barColor};"></div>
      </div>
    `;
    listEl.appendChild(card);
  }

  container.querySelector("#paycheck-btn").addEventListener("click", async () => {
    await apiFetch("/api/envelopes/paycheck-split", {
      method: "POST",
      body: JSON.stringify({ checking_account_id: 1, amount: 3630.0 })
    });
    await renderEnvelopes(container);
  });
}