import { $, escapeHtml } from "@/core/dom";
import {
  categories,
  categoryOrder,
  getComposition,
  getHistory,
} from "@/services/history.service";
import { historyItem } from "@/ui/components";
import { icon } from "@/ui/icons";

/* Filter aktif (dipertahankan antar navigasi). */
let activeFilter = "all";

function renderContent(root) {
  const all = getHistory();
  const { total, counts } = getComposition(all);
  const isEmpty = all.length === 0;

  const mixCard = $("#mix-card", root);
  const mixTotal = $("#mix-total", root);
  const mixBar = $("#mix-bar", root);
  const mixLegend = $("#mix-legend", root);
  const filters = $("#history-filters", root);
  const list = $("#history-list", root);
  const empty = $("#history-empty", root);

  empty.hidden = !isEmpty;
  mixCard.hidden = isEmpty;
  filters.hidden = isEmpty;

  if (isEmpty) {
    list.innerHTML = "";
    return;
  }

  mixTotal.textContent = total;
  mixBar.innerHTML = categoryOrder
    .filter((id) => counts[id])
    .map(
      (id) =>
        `<i style="flex:${counts[id]};background:${categories[id].color}" title="${escapeHtml(categories[id].name)}"></i>`,
    )
    .join("");
  mixLegend.innerHTML = categoryOrder
    .filter((id) => counts[id])
    .map(
      (id) =>
        `<span><s style="background:${categories[id].color}"></s>${escapeHtml(categories[id].name)} ${counts[id]}</span>`,
    )
    .join("");

  filters.innerHTML = ["all", ...categoryOrder]
    .map((id) => {
      const label = id === "all" ? "Semua" : escapeHtml(categories[id].name);
      return `<button class="chip ${activeFilter === id ? "on" : ""}" data-filter="${id}">${label}</button>`;
    })
    .join("");

  const filtered =
    activeFilter === "all"
      ? all
      : all.filter((record) => record.label === activeFilter);

  list.innerHTML = filtered.length
    ? filtered.map((record) => historyItem(record)).join("")
    : `<li><div class="empty" style="padding:26px 12px"><p>Belum ada pindaian untuk kategori ini.</p></div></li>`;
}

/**
 * Layar riwayat pindaian dengan komposisi kategori dan filter.
 */
const historyPage = {
  id: "history",
  title: "Riwayat",
  render() {
    return `
      <section class="screen tab on" data-screen="history" aria-label="Riwayat pindaian">
        <header class="page-head">
          <div>
            <p class="eyebrow">Aktivitasmu</p>
            <h1>Riwayat</h1>
          </div>
          <span class="head-emblem">${icon("clock")}</span>
        </header>

        <div class="card mix-card" id="mix-card" hidden>
          <div class="mix-head">
            <div><small>Total pindaian</small><b id="mix-total">0</b></div>
            <span class="mix-label">Komposisi sampahmu</span>
          </div>
          <div class="stack-bar" id="mix-bar"></div>
          <div class="legend" id="mix-legend"></div>
        </div>

        <div class="chips" id="history-filters" hidden></div>
        <ul class="list" id="history-list"></ul>

        <div class="empty" id="history-empty">
          <span class="empty-art">${icon("clock")}</span>
          <h3>Belum ada pindaian</h3>
          <p>Foto sampah pertamamu akan muncul di sini.</p>
          <button class="btn btn-soft" data-pick="cam">${icon("camera")}Mulai pindai</button>
        </div>
      </section>`;
  },
  mount(ctx) {
    const root = ctx.root;
    const filters = $("#history-filters", root);

    renderContent(root);

    filters.addEventListener("click", (event) => {
      const button = event.target.closest("[data-filter]");
      if (!button) return;
      activeFilter = button.dataset.filter;
      renderContent(root);
    });
  },
};

export default historyPage;
