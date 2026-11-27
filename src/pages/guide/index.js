import { $, escapeHtml, prefersReducedMotion } from "@/core/dom";
import { categories, categoryOrder } from "@/data/categories.data";
import { icon } from "@/ui/icons";

/* Kategori yang sedang terbuka (dipertahankan antar navigasi). */
let openCategory = null;

function matchesQuery(id, query) {
  if (!query) return true;
  const category = categories[id];
  const haystack = [
    category.name,
    category.examples,
    category.how.join(" "),
    category.bin.name,
    category.bin.type,
    category.fact,
  ]
    .join(" ")
    .toLowerCase();

  return haystack.includes(query);
}

function accordionMarkup(id, isOpen) {
  const category = categories[id];

  return `
    <details class="acc" data-cat="${id}" style="--c:${category.color};--tint:${category.tint}" ${isOpen ? "open" : ""}>
      <summary>
        <span class="cat-ic">${icon(category.icon)}</span>
        <span class="acc-title">
          <b>${escapeHtml(category.name)}</b>
          <small>Tempat sampah ${escapeHtml(category.bin.name)} · ${escapeHtml(category.bin.type)}</small>
        </span>
        ${icon("chevron-right", "chev")}
      </summary>
      <div class="acc-body">
        <div class="acc-block"><b>Contoh benda</b><p>${escapeHtml(category.examples)}</p></div>
        <div class="acc-block">
          <b>Cara memilah</b>
          <ol>${category.how.map((step) => `<li>${escapeHtml(step)}</li>`).join("")}</ol>
        </div>
        <div class="acc-block"><b>Tahukah kamu?</b><p>${escapeHtml(category.fact)}</p></div>
        <div class="acc-warn">${icon("hazard")}<span>${escapeHtml(category.avoid)}</span></div>
      </div>
    </details>`;
}

function emptyMarkup() {
  return `
    <div class="empty">
      <span class="empty-art">${icon("search")}</span>
      <h3>Tidak ditemukan</h3>
      <p>Coba kata lain, misalnya "botol", "kardus", atau "baterai".</p>
    </div>`;
}

function renderList(listEl, query, openId) {
  if (!listEl) return;

  const ids = categoryOrder.filter((id) => matchesQuery(id, query));
  listEl.innerHTML = ids.length
    ? ids.map((id) => accordionMarkup(id, openId === id)).join("")
    : emptyMarkup();
}

/**
 * Layar panduan memilah dengan pencarian dan accordion per kategori.
 */
const guidePage = {
  id: "guide",
  title: "Panduan",
  render(params = {}) {
    if (Object.prototype.hasOwnProperty.call(params, "category")) {
      openCategory = categories[params.category] ? params.category : null;
    }

    return `
      <section class="screen tab on" data-screen="guide" aria-label="Panduan memilah">
        <header class="page-head">
          <div>
            <p class="eyebrow">Belajar singkat</p>
            <h1>Panduan memilah</h1>
          </div>
          <span class="head-emblem">${icon("book")}</span>
        </header>

        <p class="lead">Cari jenis sampahmu, lalu lihat ke mana harus dibuang.</p>

        <label class="search">
          ${icon("search")}
          <input id="guide-q" type="search" placeholder="Cari: botol, kardus, baterai…" autocomplete="off">
          <button class="search-clear" id="guide-clear" aria-label="Hapus pencarian" hidden>${icon("close")}</button>
        </label>

        <div class="guide-list" id="guide-list"></div>
      </section>`;
  },
  mount(ctx) {
    const root = ctx.root;
    const input = $("#guide-q", root);
    const clear = $("#guide-clear", root);
    const list = $("#guide-list", root);

    renderList(list, "", openCategory);

    const update = () => {
      const query = input.value.trim().toLowerCase();
      clear.hidden = !query;
      renderList(list, query, query ? null : openCategory);
    };

    input.addEventListener("input", update);

    clear.addEventListener("click", () => {
      input.value = "";
      update();
      input.focus();
    });

    if (openCategory) {
      requestAnimationFrame(() => {
        const item = list.querySelector(`.acc[data-cat="${openCategory}"]`);
        item?.scrollIntoView({
          behavior: prefersReducedMotion() ? "auto" : "smooth",
          block: "start",
        });
      });
    }

    /* Hanya satu kategori terbuka pada satu waktu. */
    const onToggle = (event) => {
      const details = event.target;
      if (!details?.matches || !details.matches(".acc")) return;

      if (details.open) {
        openCategory = details.dataset.cat;
        list.querySelectorAll(".acc").forEach((other) => {
          if (other !== details) other.open = false;
        });
      } else if (openCategory === details.dataset.cat) {
        openCategory = null;
      }
    };

    root.addEventListener("toggle", onToggle, true);
    ctx.onCleanup(() => root.removeEventListener("toggle", onToggle, true));
  },
};

export default guidePage;
