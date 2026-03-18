const els = {
  grid: document.getElementById("grid"),
  empty: document.getElementById("empty"),
  notice: document.getElementById("notice"),
  stats: document.getElementById("stats"),
  q: document.getElementById("q"),
  source: document.getElementById("source"),
  range: document.getElementById("range"),
  customDays: document.getElementById("customDays"),
  bookmarked: document.getElementById("bookmarked"),
  refresh: document.getElementById("refresh"),
  subtitle: document.getElementById("subtitle"),
};

function fmtDate(iso) {
  try {
    const d = new Date(iso);
    return d.toLocaleString();
  } catch {
    return iso;
  }
}

function sentimentClass(label) {
  if (label === "positive") return "sent-pos";
  if (label === "negative") return "sent-neg";
  return "sent-neu";
}

function escapeHtml(s) {
  return (s ?? "").toString()
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function api(path, opts) {
  const res = await fetch(path, opts);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return await res.json();
}

function renderStats(items) {
  const by = items.reduce((acc, it) => {
    const k = it.article_type || "unknown";
    acc[k] = (acc[k] || 0) + 1;
    return acc;
  }, {});
  const bits = [
    `<span class="pill"><b>${items.length}</b> items</span>`,
    ...Object.entries(by).map(([k, v]) => `<span class="pill"><b>${v}</b> ${escapeHtml(k)}</span>`),
  ];
  els.stats.innerHTML = bits.join("");
}

function card(item) {
  const sent = item.sentiment || { label: "neutral", score: 0 };
  const scls = sentimentClass(sent.label);
  const bookmarkCls = item.bookmarked ? "bookmark on" : "bookmark";
  const bookmarkTxt = item.bookmarked ? "Bookmarked" : "Bookmark";

  return `
    <div class="card" data-id="${escapeHtml(item.id)}">
      <div class="cardTop">
        <div>
          <h3>${escapeHtml(item.title)}</h3>
          <div class="meta">
            <span class="tag source">${escapeHtml((item.article_type || "source").toUpperCase())}</span>
            <span class="tag ${scls}">${escapeHtml(sent.label)} (${sent.score.toFixed(2)})</span>
            <span class="tag">${escapeHtml(fmtDate(item.created_at))}</span>
          </div>
        </div>
      </div>
      <div class="summary">${escapeHtml(item.summary)}</div>
      <div class="actions">
        <a class="link" href="${escapeHtml(item.url)}" target="_blank" rel="noreferrer">Read more →</a>
        <button class="${bookmarkCls}" type="button">${bookmarkTxt}</button>
      </div>
    </div>
  `;
}

async function load() {
  const params = new URLSearchParams();
  let days = 15;
  if (els.range.value === "custom") {
    const n = parseInt(els.customDays.value || "7", 10);
    days = Number.isFinite(n) ? n : 7;
    days = Math.max(1, Math.min(30, days));
    els.customDays.value = String(days);
  } else {
    days = parseInt(els.range.value, 10);
  }
  params.set("hours", String(days * 24));
  if (els.q.value.trim()) params.set("q", els.q.value.trim());
  params.set("source", els.source.value);
  if (els.bookmarked.checked) params.set("bookmarked", "1");

  const items = await api(`/api/items?${params.toString()}`);
  renderStats(items);
  els.grid.innerHTML = items.map(card).join("");
  els.empty.hidden = items.length !== 0;
}

async function toggleBookmark(cardEl) {
  const id = cardEl.getAttribute("data-id");
  const btn = cardEl.querySelector("button.bookmark");
  const isOn = btn.classList.contains("on");
  if (isOn) {
    await api(`/api/bookmarks/${encodeURIComponent(id)}`, { method: "DELETE" });
  } else {
    await api(`/api/bookmarks/${encodeURIComponent(id)}`, { method: "POST" });
  }
  await load();
}

async function init() {
  try {
    const me = await api("/api/me");
    els.subtitle.textContent = `Hello ${me.name} — personalized ranking, sentiment & bookmarks`;
  } catch {
    els.subtitle.textContent = "Personalized ranking, sentiment & bookmarks";
  }

  // Fetch config to show countdown to next 12am email (local time).
  try {
    const cfg = await api("/api/config");
    const target = cfg.nextEmailLocal ? new Date(cfg.nextEmailLocal) : null;
    if (target && !Number.isNaN(target.getTime())) {
      const update = () => {
        const now = new Date();
        let diff = Math.max(0, Math.floor((target - now) / 1000));
        const h = String(Math.floor(diff / 3600)).padStart(2, "0");
        diff %= 3600;
        const m = String(Math.floor(diff / 60)).padStart(2, "0");
        const s = String(diff % 60).padStart(2, "0");
        els.notice.hidden = false;
        els.notice.textContent = `Next daily email (last 24h) at 12:00 AM (your local time) in ${h}:${m}:${s}`;
      };
      update();
      setInterval(update, 1000);
    }
  } catch (e) {
    // ignore
  }

  els.refresh.addEventListener("click", load);
  els.q.addEventListener("input", () => { window.clearTimeout(window.__t); window.__t = window.setTimeout(load, 250); });
  els.source.addEventListener("change", load);
  els.range.addEventListener("change", () => {
    const isCustom = els.range.value === "custom";
    els.customDays.hidden = !isCustom;
    load();
  });
  els.customDays.addEventListener("input", () => { window.clearTimeout(window.__t2); window.__t2 = window.setTimeout(load, 250); });
  els.bookmarked.addEventListener("change", load);
  els.grid.addEventListener("click", (e) => {
    const btn = e.target.closest("button.bookmark");
    if (!btn) return;
    const cardEl = e.target.closest(".card");
    if (cardEl) toggleBookmark(cardEl);
  });

  await load();
}

init();

